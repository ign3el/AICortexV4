"""Forge Proxy Module - Code-Server Integration with Sovereign Skin

Migrated from kernel.py lines 2138-2353
Proxies code-server on port 8080 with CSS/JS injection for Sovereign branding.
"""

import os
import sys
import re
import logging
from typing import Dict, Any
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import RedirectResponse
import httpx

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

logger = logging.getLogger("AgenticCortex.Forge")

router = APIRouter(tags=["forge"])

# Constants
CODE_SERVER_URL = "http://127.0.0.1:8080"
FORGE_PREFIX = "/sovereign/forge"

# Sovereign Skin CSS/JS Injection
SOVEREIGN_SKIN = """
<style id="sovereign-skin">
    /* THE HIJACK SKIN (V5.2 SOVEREIGN ELITE) */
    :root {
        --vscode-editor-background: transparent !important;
        --vscode-sideBar-background: rgba(4, 4, 10, 0.4) !important;
        --vscode-activityBar-background: rgba(2, 2, 5, 0.8) !important;
        --vscode-statusBar-background: transparent !important;
        --vscode-list-hoverBackground: rgba(0, 243, 255, 0.1) !important;
    }
    
    /* Global Transparency & Explorer Restoration */
    body, .monaco-workbench, .part.editor, .monaco-editor, .monaco-editor .margin, .monaco-editor-background, .getting-started-container {
        background: transparent !important;
    }

    /* UI Visibility: RESTORE ActivityBar & Explorer */
    .monaco-workbench .part.titlebar, .monaco-workbench .part.banner { 
        display: none !important; 
    }

    /* Activity Bar: Glass Pillar */
    .monaco-workbench .part.activitybar {
        background: rgba(2, 2, 5, 0.9) !important;
        backdrop-filter: blur(25px);
        border-right: 1px solid rgba(0, 243, 255, 0.15) !important;
        z-index: 100 !important;
    }
    
    /* Sidebar (Explorer): Glass Panel */
    .monaco-workbench .part.sidebar { 
        backdrop-filter: blur(40px);
        background: rgba(4, 4, 10, 0.3) !important;
        border-right: 1px solid rgba(0, 243, 255, 0.1) !important;
    }

    /* Sidebar Title Restoration (Minimalist) */
    .monaco-workbench .part.sidebar > .title { 
        display: flex !important;
        background: rgba(0, 243, 255, 0.05) !important;
        color: #00f3ff !important;
        font-weight: 800;
        letter-spacing: 1px;
    }
    
    /* Status Bar: The Neon Pulse */
    .monaco-workbench .part.statusbar {
        background: rgba(0, 243, 255, 0.05) !important;
        border-top: 1px solid rgba(0, 243, 255, 0.2) !important;
        color: #00f3ff !important;
    }

    /* Welcome Page Transparency */
    .welcomePage, .gettingStartedContainer { background: transparent !important; }

    /* Scrollbars: Liquid Neon */
    ::-webkit-scrollbar { width: 4px; height: 4px; }
    ::-webkit-scrollbar-thumb { background: #00f3ff !important; border-radius: 10px; }
</style>
<script>
    (function() {
        // Sovereign Universal Interceptor (V5.2)
        const hijack = (url) => {
            if (typeof url === 'string') {
                return url.replace(/(https?[:/]+|https?[:]\\\\/\\\\/)(127\\.0\\.0\\.1|localhost):8080/g, '$1localhost:8888/sovereign/forge');
            }
            return url;
        };

        const originalFetch = window.fetch;
        window.fetch = function(input, init) { return originalFetch(hijack(input), init); };

        const originalOpen = XMLHttpRequest.prototype.open;
        XMLHttpRequest.prototype.open = function() {
            arguments[1] = hijack(arguments[1]);
            return originalOpen.apply(this, arguments);
        };

        const originalWorker = window.Worker;
        window.Worker = function(scriptURL, options) { return new originalWorker(hijack(scriptURL), options); };

        setInterval(() => {
            if (!document.body.classList.contains('sovereign-v52')) {
                document.body.classList.add('sovereign-v52');
                document.querySelectorAll('.monaco-workbench .part').forEach(p => p.style.boxShadow = 'none');
            }
        }, 1000);
    })();
</script>
"""


async def proxy_request(method: str, path: str, request: Request, body: bytes = None) -> Response:
    """Proxy request to code-server with URL rewriting."""
    url = f"{CODE_SERVER_URL}/{path}"
    
    # Prepare headers
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)  # httpx recalculates
    
    # Get query params
    params = dict(request.query_params)
    
    # Make proxy request
    async with httpx.AsyncClient() as client:
        try:
            proxy_resp = await client.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                content=body,
                follow_redirects=True,
                timeout=30.0
            )
        except Exception as e:
            logger.error(f"Forge Proxy Error: {e}")
            raise HTTPException(status_code=502, detail=f"Forge engine offline: {str(e)}")
    
    content_type = proxy_resp.headers.get("content-type", "")
    
    # Process text content for URL rewriting and skin injection
    is_text = any(m in content_type for m in ["text/", "javascript", "json", "xml", "application/javascript"]) or not content_type
    
    if is_text:
        try:
            text = proxy_resp.text
        except:
            text = ""
        
        if text:
            # URL rewriting - comprehensive origin erasure
            origin_pattern = r'(https?[:]/*|//|https?[:]\/\/)(?:127\.0\.0\.1|localhost):8080'
            text = re.sub(origin_pattern, r'\1localhost:8888/sovereign/forge', text, flags=re.IGNORECASE)
            
            # HTML-specific processing
            if "text/html" in content_type:
                # Strip Meta CSP Tags
                text = re.sub(r'<meta http-equiv=["\']Content-Security-Policy["\'].*?>', '', text, 
                            flags=re.IGNORECASE | re.DOTALL)
                
                # Inject Sovereign Skin
                if 'id="sovereign-skin"' not in text:
                    text = text.replace("</head>", f"{SOVEREIGN_SKIN}</head>")
            
            # Return processed text response
            resp_headers = {k.lower(): v for k, v in proxy_resp.headers.items() 
                          if k.lower() not in ["content-security-policy", "x-frame-options"]}
            
            return Response(
                content=text,
                media_type=content_type,
                headers=resp_headers
            )
    
    # Binary/Resource responses - just sanitize headers
    resp_headers = {k.lower(): v for k, v in proxy_resp.headers.items()}
    for h in ["content-security-policy", "content-security-policy-report-only", 
              "x-frame-options", "strict-transport-security"]:
        resp_headers.pop(h, None)
    
    # Add CORS headers
    resp_headers.update({
        "access-control-allow-origin": "*",
        "access-control-allow-methods": "GET, POST, PUT, DELETE, OPTIONS",
        "access-control-allow-headers": "*",
        "access-control-expose-headers": "*"
    })
    
    return Response(
        content=proxy_resp.content,
        status_code=proxy_resp.status_code,
        headers=resp_headers
    )


@router.api_route("/sovereign/forge/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])
async def forge_proxy(path: str, request: Request):
    """
    Sovereign Hijack Proxy - Intercepts and skins code-server on Port 8080.
    
    Features:
    - Proxies all requests to code-server
    - URL rewriting (127.0.0.1:8080 → localhost:8888/sovereign/forge)
    - CSS injection for Sovereign skin (glass UI, neon accents)
    - JavaScript interceptor for fetch/XHR/Worker
    - CORS header sanitization
    - CSP stripping
    """
    body = await request.body() if request.method in ["POST", "PUT"] else None
    return await proxy_request(request.method, path, request, body)


@router.get("/sovereign/forge")
async def forge_root():
    """Redirect to forge root with trailing slash."""
    return RedirectResponse(url="/sovereign/forge/")


# Ghost Asset Redirects (Fixes 404s)

@router.get("/stable-{hash}/{path:path}")
async def redirect_stable_assets(hash: str, path: str):
    """Reroutes VS Code stable assets to the Forge Proxy."""
    return RedirectResponse(
        url=f"/sovereign/forge/stable-{hash}/{path}",
        headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS"}
    )


@router.get("/static/{path:path}")
async def redirect_static_assets(path: str):
    """Reroutes legacy VS Code static assets."""
    return RedirectResponse(
        url=f"/sovereign/forge/static/{path}",
        headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS"}
    )


@router.get("/_vscode/{path:path}")
async def redirect_internal_vscode(path: str):
    """Reroutes internal VS Code signals."""
    return RedirectResponse(
        url=f"/sovereign/forge/_vscode/{path}",
        headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS"}
    )


@router.get("/vscode-remote-resource")
async def redirect_remote_resource(path: str = None, tkn: str = None):
    """Reroutes VS Code remote resource fetches."""
    url = f"/sovereign/forge/vscode-remote-resource?path={path}"
    if tkn:
        url += f"&tkn={tkn}"
    return RedirectResponse(
        url=url,
        headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS"}
    )


__all__ = ['router', 'forge_proxy']
