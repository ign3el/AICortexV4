# Sovereign Bridge

This extension provides a REST API bridge to allow external UIs (like the Sovereign Dashboard) to interact with VS Code's internal APIs.

## Features

- **File System API**: `POST /api/fs/readdir`, `/api/fs/read`, `/api/fs/write`
- **Terminal API**: `POST /api/term/create`
- **Health Check**: `GET /api/health`

## Usage

This extension starts an Express server on port 9090.
