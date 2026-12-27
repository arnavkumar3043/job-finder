import httpx
import warnings

# Initialize tracker and client
class HTTPClient:
    def __init__(self):
        # Initialize the client once for the lifetime of the object
        self.total_sent = 0
        self.total_received = 0
        self.is_closed=False
        self.client = httpx.AsyncClient(
            event_hooks={'request': [self.request_hook]}, follow_redirects=True
        )

    async def request_hook(self, request):
            """
            This one we actually use a hook because we don't need to download anything as we created it
            """
            request_line = f"{request.method} {request.url.raw_path} HTTP/1.1\r\n"
            body = request.content or b''
            sent = len(request_line) + len(request.headers) + 2 + len(body)  # +2 for final \r\n
            self.total_sent += sent

    async def response_hook(self, response):
        """
        Hook is not used because then it will download twice and fail for streaming. We don't use this for streaming
        """
        # Status line + headers
        status_line = f"HTTP/1.1 {response.status_code} {response.reason_phrase}\r\n"
        body = response.content if hasattr(response, '_content') else b''
        received = len(status_line) + len(response.headers) + 2 + len(body)
        self.total_received += received

    async def stream_lines(self, response):
        async for line in response.aiter_lines():
            self.total_received += len(line)
            yield line

    async def get(self, *args, **kwargs):
        x=await self.client.get(*args, **kwargs)
        await self.response_hook(x)
        return x

    async def post(self, *args, **kwargs):
        x=await self.client.post(*args, **kwargs)
        await self.response_hook(x)
        return x

    async def head(self, *args, **kwargs):
        x=await self.client.head(*args, **kwargs)
        await self.response_hook(x)
        return x

    async def send(self, *args, **kwargs):
        x=await self.client.send(*args, **kwargs)
        await self.response_hook(x)
        return x

    async def stream(self, method, url, **kwargs):
        return self.client.stream(method, url, **kwargs)

    async def close(self):
        await self.client.aclose()
        self.is_closed=True
    
    def print_stats(self):
        stats = {"sent": self.total_sent, "received": self.total_received}
        
        for direction, value in stats.items():
            mb = value / (1024 * 1024)
            kb = value / 1024
            
            # Printing cleanly with 2 decimal places
            print(f"{direction.capitalize()}: {mb:.2f} MB ({kb:.2f} KB)")
        print("\n")
    
    def __del__(self):
        if not self.is_closed:
            # We use warnings instead of raising an Error in __del__
            # because raising an exception in __del__ can crash 
            # the interpreter or leave it in a broken state.
            warnings.warn(
                "HTTPClient was garbage collected without being closed! "
                "Ensure you call 'await client.close()' explicitly.",
                ResourceWarning
            )


