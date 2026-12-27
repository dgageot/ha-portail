"""The client against a board that loses requests and answers."""

import asyncio
import importlib.util
from pathlib import Path
import sys
import unittest

import aiohttp
from aiohttp import web

PATH = Path(__file__).parents[1] / "custom_components/portail/api.py"
spec = importlib.util.spec_from_file_location("portail_api", PATH)
api = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = api
spec.loader.exec_module(api)


class ClientTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.seen = []
        self.lose = 0
        self.answer = (200, "ok")
        app = web.Application()
        app.router.add_route("*", "/{path:.*}", self.handle)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        self.host = "127.0.0.1:%d" % self.runner.addresses[0][1]
        self.session = aiohttp.ClientSession()
        self.client = api.PortailClient(self.session, self.host, "123456")

    async def asyncTearDown(self):
        await self.session.close()
        await self.runner.cleanup()

    async def handle(self, request):
        self.seen.append((request.path, request.headers.get("X-Press")))
        if self.lose:
            self.lose -= 1
            request.transport.close()
        return web.Response(status=self.answer[0], text=self.answer[1])

    async def test_repeats_the_same_number(self):
        self.lose = 3
        await self.client.order("/open/both")
        self.assertEqual(4, len(self.seen))
        self.assertEqual(1, len(set(self.seen)))
        await self.client.order("/open/both")
        self.assertEqual(2, len(set(self.seen)))

    async def test_stop_ends_the_repetition(self):
        self.lose = 1000
        order = asyncio.create_task(self.client.order("/close/both"))
        await asyncio.sleep(0.3)
        self.lose = 0
        await self.client.order("/stop")
        await order
        self.assertEqual("/stop", self.seen[-1][0])

    async def test_refusals_are_not_repeated(self):
        self.answer = (400, "the gate is already moving")
        with self.assertRaises(api.Refused):
            await self.client.order("/open/both")
        self.answer = (403, "wrong code")
        with self.assertRaises(api.InvalidCode):
            await self.client.check_code()
        self.assertEqual(2, len(self.seen))

    async def test_state(self):
        self.answer = (200, "closed")
        self.assertEqual("closed", await self.client.state())
        self.answer = (200, "<html>")
        with self.assertRaises(api.PortailError):
            await self.client.state()


if __name__ == "__main__":
    unittest.main()
