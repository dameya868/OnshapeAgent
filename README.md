# OnshapeAgent

An AI-powered CAD design and manufacturing analysis system built with the [Claude Agent SDK](https://github.com/anthropics/claude-cookbooks/tree/main/claude_agent_sdk). The agent designs parts in Onshape and automatically runs Design for Manufacturability (DFM) checks on them.

## Overview

The system has two components:

### 1. Onshape Agent (`onshape_agent/`)
A Claude-powered agent that interacts with Onshape via the Onshape MCP server. It can:
- Create and manage CAD documents, part studios, and assemblies
- Build 3D geometry using sketches, extrudes, fillets, chamfers, and more
- Query part properties, features, and bounding boxes
- Once a part is designed, invoke the DFM MCP server to analyse it for manufacturability

### 2. DFM MCP Server (`dfm-mcp/`)
An MCP server that provides Design for Manufacturability analysis tools. Currently supports sheet metal inspection, validating:
- Hole diameters relative to material thickness
- Edge clearances
- Hole-to-hole spacing

The agent calls this server after designing a part to catch manufacturability issues before fabrication.

## Workflow

```
User prompt
    │
    ▼
Onshape Agent (claude-haiku-4-5)
    │
    ├── Onshape MCP Server ──► Design part in Onshape
    │
    └── DFM MCP Server ──────► Analyse part for manufacturability
                                └── Report issues (hole size, clearances, spacing)
```

## Setup

### Prerequisites
- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)
- An [Onshape API key](https://dev-portal.onshape.com/)

### Installation

```bash
# Clone the repo
git clone https://github.com/dameya868/OnshapeAgent.git
cd OnshapeAgent

# Install dependencies
pip install -e dfm-mcp/
pip install claude-agent-sdk python-dotenv
```

### Configuration

```bash
cp onshape_agent/.env.example onshape_agent/.env
```

Edit `onshape_agent/.env` and fill in your credentials:

```
ANTHROPIC_API_KEY=your_anthropic_api_key_here
ONSHAPE_ACCESS_KEY=your_onshape_access_key_here
ONSHAPE_SECRET_KEY=your_onshape_secret_key_here
```

## Usage

```python
import asyncio
from onshape_agent.onshapeagent import send_query

asyncio.run(send_query(
    "Create a sheet metal bracket with four mounting holes, "
    "then run DFM checks on it."
))
```

Or run directly:

```bash
cd onshape_agent
python onshapeagent.py
```

## Security

Never commit your `.env` file. API keys must be kept in environment variables — see `.env.example` for the required variables.
