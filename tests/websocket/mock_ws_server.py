import asyncio
from collections import namedtuple

import websockets


class MockWebSocketServer:
    def __init__(self, host="localhost", port=8765):
        self.host = host
        self.port = port
        self.server = None
        self.active_websockets = set()

    async def handler(self, websocket):
        self.active_websockets.add(websocket)
        try:
            async for message in websocket:
                # Echo the message back to the client
                await websocket.send(message)
        except websockets.ConnectionClosed:
            pass
        finally:
            self.active_websockets.discard(websocket)

    async def start(self):
        self.server = await websockets.serve(self.handler, self.host, self.port)

    async def stop(self):
        if self.server:
            self.server.close(close_connections=True)
            await asyncio.sleep(0.2)  # Allow cleanup
        self.active_websockets.clear()

    async def restart_with_error(self):
        # First trigger the error on active connections
        await self.trigger_connection_closed_error()
        # Then fully stop the server and free the port
        if self.server:
            self.server.close(close_connections=False)
            await asyncio.sleep(1)  # Ensure the port is freed up
            self.server = None
        # Start a new server
        await self.start()

    async def trigger_connection_closed_error(self):
        websockets_copy = list(self.active_websockets)
        self.active_websockets.clear()

        tasks = [
            asyncio.create_task(ws.close(code=4000, reason="Abnormal closure"))
            for ws in websockets_copy
        ]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


# Function to start the mock server
async def start_mock_server():
    server = MockWebSocketServer()
    await server.start()
    return server
