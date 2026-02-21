import sys
import os
import asyncio

# Setup path
PROJECT_ROOT = "c:\\AICortexV4"
sys.path.append(PROJECT_ROOT)
sys.path.append(os.path.join(PROJECT_ROOT, "kernel"))

from model_router import intelligent_router

async def test():
    print("Testing intelligent_router return value...")
    messages = [{"role": "user", "content": "hello"}]
    try:
        # Mocking the AI call by setting a very short timeout and catching the failure
        # Or just checking the signature
        import inspect
        sig = inspect.signature(intelligent_router)
        print(f"Signature: {sig}")
        
        # Try a real call with a fake agent
        res = await intelligent_router("Support", messages)
        print(f"Returned values count: {len(res)}")
        print(f"Values: {res}")
        
        # Simulate the unpacking
        a, b, c, d, e = res
        print("Successfully unpacked 5 values")
        
        # Test 4 value unpack (should fail)
        try:
            a, b, c, d = res
            print("Successfully unpacked 4 values (SHOULD NOT HAPPEN)")
        except ValueError as ve:
            print(f"Caught expected error for 4 values: {ve}")
            
    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test())
