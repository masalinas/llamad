#!/usr/bin/env python3
"""Deterministic two-pass Technical Architecture PDF generator for Llamad Platform.

Usage:
    uv run --with pypdf python3 docs/generate_tech_pdf.py

Produces:
    - docs/doc-tech.html  (HTML5/CSS3 + inline SVG vector diagrams)
    - docs/doc-tech.pdf   (A4 PDF with exact clickable ToC + hierarchical Document Outlines)
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader, PdfWriter

DOCS_DIR = Path(__file__).resolve().parent
HTML_OUT = DOCS_DIR / "doc-tech.html"
PDF_OUT = DOCS_DIR / "doc-tech.pdf"


@dataclass
class SubSection:
    anchor: str
    number: str
    title: str


@dataclass
class SectionSpec:
    anchor: str
    number: str
    title: str
    subsections: list[SubSection] = field(default_factory=list)


TOC_STRUCTURE: list[SectionSpec] = [
    SectionSpec(
        "sec-1",
        "1.",
        "Project Overview & Global Architecture",
        [
            SubSection("sec-1-1", "1.1", "Architectural Principles & Multi-Repo Separation"),
            SubSection("sec-1-2", "1.2", "Global Architecture Diagram"),
            SubSection("sec-1-3", "1.3", "Repository Responsibility Matrix"),
        ],
    ),
    SectionSpec(
        "sec-2",
        "2.",
        "Project Folder Tree",
        [
            SubSection("sec-2-1", "2.1", "Repository llamad-store (OpenSpec Governance, Contracts & Docs)"),
            SubSection("sec-2-2", "2.2", "Repository llamad-server (Coordinator & NVIDIA GPU Agent)"),
            SubSection("sec-2-3", "2.3", "Repository llamad-portal (React 19 Web Operator Portal)"),
        ],
    ),
    SectionSpec(
        "sec-3",
        "3.",
        "Spec-Driven Governance & Agentic Workflow (OpenSpec)",
        [
            SubSection("sec-3-1", "3.1", "Centralized Store vs. Implementation Repositories"),
            SubSection("sec-3-2", "3.2", "Four-Phase Agentic Change Lifecycle"),
            SubSection("sec-3-3", "3.3", "Master Specifications & Archived Changes"),
        ],
    ),
    SectionSpec(
        "sec-4",
        "4.",
        "Contracts, Persistence & Backend Design (llamad-server)",
        [
            SubSection("sec-4-1", "4.1", "Public Coordinator REST & SSE Contract (/api/v1)"),
            SubSection("sec-4-2", "4.2", "Internal GPU Node Agent Contract (/agent/v1)"),
            SubSection("sec-4-3", "4.3", "SQLite Schema, Startup Reconciliation & Execution Security"),
        ],
    ),
    SectionSpec(
        "sec-5",
        "5.",
        "Distributed GPU Telemetry, Deployment Lifecycle & SSE Flow",
        [
            SubSection("sec-5-1", "5.1", "End-to-End Deployment & Telemetry Pipeline Diagram"),
            SubSection("sec-5-2", "5.2", "Process Lifecycle, /health Polling & Ring-Buffer Logs"),
            SubSection("sec-5-3", "5.3", "NVIDIA Telemetry Strategy (pynvml + nvidia-smi Fallback)"),
        ],
    ),
    SectionSpec(
        "sec-6",
        "6.",
        "Web Operator Portal (llamad-portal)",
        [
            SubSection("sec-6-1", "6.1", "Typed API Layer, SSE Hooks & Vite Development Proxy"),
            SubSection("sec-6-2", "6.2", "Four Primary Views & Progressive Deployment Modal"),
        ],
    ),
    SectionSpec(
        "sec-7",
        "7.",
        "Tech Stack & Complete Dependencies Matrix",
        [
            SubSection("sec-7-1", "7.1", "Backend Dependencies (llamad-server)"),
            SubSection("sec-7-2", "7.2", "Frontend Dependencies (llamad-portal)"),
            SubSection("sec-7-3", "7.3", "Runtime Requirements & Verified Quality Suites"),
        ],
    ),
    SectionSpec(
        "sec-8",
        "8.",
        "Containerized Delivery, Docker Hub & Compose",
        [
            SubSection("sec-8-1", "8.1", "Self-Contained Multi-CUDA Server Image (llamad-server)"),
            SubSection("sec-8-2", "8.2", "Production Portal Image & Unbuffered SSE Proxy (llamad-portal)"),
            SubSection("sec-8-3", "8.3", "Docker Hub Publishing (Local publish.sh & GitHub Actions CI)"),
            SubSection("sec-8-4", "8.4", "Profile-Based Host-Networked Docker Compose (llamad-store/deploy)"),
        ],
    ),
    SectionSpec(
        "sec-9",
        "9.",
        "Local Startup Guide, Verification & PDF Regeneration",
        [
            SubSection("sec-9-1", "9.1", "Prerequisites & Environment Variables"),
            SubSection("sec-9-2", "9.2", "Starting GPU Agents, Coordinator & Web Portal"),
            SubSection("sec-9-3", "9.3", "End-to-End cURL Smoke Test & Automated Test Suites"),
            SubSection("sec-9-4", "9.4", "Deterministic Regeneration of This Technical PDF"),
        ],
    ),
]


def find_chrome() -> str:
    for candidate in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(candidate)
        if found:
            return found
    raise FileNotFoundError("Google Chrome or Chromium is required to render the PDF.")


def render_svg_architecture() -> str:
    return """
<svg viewBox="0 0 860 390" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
    <marker id="arrow-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
    </marker>
  </defs>

  <!-- Top Store Banner -->
  <rect x="12" y="10" width="836" height="52" rx="8" fill="#0f172a"/>
  <text x="430" y="31" text-anchor="middle" fill="#ffffff" font-size="13" font-weight="700" font-family="sans-serif">
    llamad-store — Single Source of Truth (OpenSpec + OpenAPI 3.1.0)
  </text>
  <text x="430" y="49" text-anchor="middle" fill="#93c5fd" font-size="10.5" font-family="monospace">
    contracts/openapi.yaml  |  openspec/specs/ (4 master specs)  |  deploy/compose.yaml  |  docs/
  </text>

  <!-- Column 1: Frontend Portal -->
  <rect x="12" y="82" width="236" height="236" rx="8" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
  <rect x="12" y="82" width="236" height="30" rx="8" fill="#1d4ed8"/>
  <rect x="12" y="100" width="236" height="12" fill="#1d4ed8"/>
  <text x="130" y="101" text-anchor="middle" fill="#ffffff" font-size="11.5" font-weight="700" font-family="sans-serif">
    llamad-portal (:5173)
  </text>
  <text x="26" y="132" fill="#1e3a8a" font-size="11" font-weight="700" font-family="sans-serif">React 19 + TypeScript 5.7</text>
  <text x="26" y="150" fill="#334155" font-size="10" font-family="sans-serif">• Vite 6 + Tailwind CSS v4 (dark UI)</text>
  <text x="26" y="166" fill="#334155" font-size="10" font-family="sans-serif">• 4 Views: Nodes, Deployments,</text>
  <text x="34" y="180" fill="#334155" font-size="10" font-family="sans-serif">Models, Presets</text>
  <text x="26" y="196" fill="#334155" font-size="10" font-family="sans-serif">• Visual -ts sliders + Preview</text>
  <text x="26" y="212" fill="#334155" font-size="10" font-family="sans-serif">• EventSource(/api/v1/events)</text>
  <text x="26" y="228" fill="#334155" font-size="10" font-family="sans-serif">• LogDrawer SSE + ErrorEnvelope</text>
  <rect x="24" y="246" width="212" height="58" rx="6" fill="#0f172a"/>
  <text x="130" y="264" text-anchor="middle" fill="#67e8f9" font-size="10.5" font-weight="700" font-family="sans-serif">Vite Dev Proxy</text>
  <text x="130" y="281" text-anchor="middle" fill="#e2e8f0" font-size="9.5" font-family="monospace">/api/* → http://localhost:8080</text>
  <text x="130" y="295" text-anchor="middle" fill="#94a3b8" font-size="9" font-family="monospace">Prod: VITE_API_BASE_URL</text>

  <!-- Column 2: Coordinator -->
  <rect x="284" y="82" width="276" height="236" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>
  <rect x="284" y="82" width="276" height="30" rx="8" fill="#047857"/>
  <rect x="284" y="100" width="276" height="12" fill="#047857"/>
  <text x="422" y="101" text-anchor="middle" fill="#ffffff" font-size="11.5" font-weight="700" font-family="sans-serif">
    llamad-coordinator (:8080) — FastAPI
  </text>
  <text x="298" y="132" fill="#065f46" font-size="11" font-weight="700" font-family="sans-serif">Control Plane (/api/v1/* + SSE)</text>
  <text x="298" y="150" fill="#334155" font-size="10" font-family="sans-serif">• DeploymentManager: argv exec (no shell)</text>
  <text x="298" y="166" fill="#334155" font-size="10" font-family="sans-serif">• Port conflict guard (409 PORT_IN_USE)</text>
  <text x="298" y="182" fill="#334155" font-size="10" font-family="sans-serif">• ModelCatalog: Ollama blobs + .gguf</text>
  <text x="298" y="198" fill="#334155" font-size="10" font-family="sans-serif">• Local node (isLocal=true) in-process</text>
  <text x="298" y="214" fill="#334155" font-size="10" font-family="sans-serif">• ClusterEventHub + /health poller</text>

  <rect x="296" y="230" width="122" height="74" rx="6" fill="#ffffff" stroke="#10b981" stroke-width="1"/>
  <text x="357" y="248" text-anchor="middle" fill="#065f46" font-size="10" font-weight="700" font-family="sans-serif">SQLite (llamad.db)</text>
  <text x="357" y="264" text-anchor="middle" fill="#475569" font-size="9" font-family="monospace">nodes / presets</text>
  <text x="357" y="278" text-anchor="middle" fill="#475569" font-size="9" font-family="monospace">deployments</text>
  <text x="357" y="294" text-anchor="middle" fill="#64748b" font-size="8.5" font-family="sans-serif">Startup PID reconcile</text>

  <rect x="426" y="230" width="122" height="74" rx="6" fill="#ffffff" stroke="#10b981" stroke-width="1"/>
  <text x="487" y="248" text-anchor="middle" fill="#065f46" font-size="10" font-weight="700" font-family="sans-serif">llama-server</text>
  <text x="487" y="264" text-anchor="middle" fill="#475569" font-size="9" font-family="monospace">--host 0.0.0.0:8081</text>
  <text x="487" y="278" text-anchor="middle" fill="#475569" font-size="9" font-family="monospace">-ts 0.33,0.67 -fa on</text>
  <text x="487" y="294" text-anchor="middle" fill="#64748b" font-size="8.5" font-family="sans-serif">/health 503 → 200</text>

  <!-- Column 3: Remote GPU Node -->
  <rect x="596" y="82" width="252" height="236" rx="8" fill="#fefce8" stroke="#eab308" stroke-width="1.5"/>
  <rect x="596" y="82" width="252" height="30" rx="8" fill="#a16207"/>
  <rect x="596" y="100" width="252" height="12" fill="#a16207"/>
  <text x="722" y="101" text-anchor="middle" fill="#ffffff" font-size="11.5" font-weight="700" font-family="sans-serif">
    NVIDIA GPU Node (ameno.*)
  </text>

  <rect x="608" y="124" width="228" height="92" rx="6" fill="#ffffff" stroke="#ca8a04" stroke-width="1"/>
  <text x="722" y="142" text-anchor="middle" fill="#854d0e" font-size="10.5" font-weight="700" font-family="sans-serif">llamad-agent (:9090) — FastAPI</text>
  <text x="618" y="159" fill="#334155" font-size="9.5" font-family="monospace">Bearer Auth (hmac.compare_digest)</text>
  <text x="618" y="175" fill="#334155" font-size="9.5" font-family="monospace">GET  /agent/v1/status</text>
  <text x="618" y="191" fill="#334155" font-size="9.5" font-family="monospace">POST /agent/v1/rpc/{start|stop|rst}</text>
  <text x="618" y="207" fill="#334155" font-size="9.5" font-family="monospace">GET  /agent/v1/rpc/logs (SSE)</text>

  <rect x="608" y="228" width="228" height="76" rx="6" fill="#ffffff" stroke="#ca8a04" stroke-width="1"/>
  <text x="722" y="246" text-anchor="middle" fill="#854d0e" font-size="10.5" font-weight="700" font-family="sans-serif">rpc-server (:50052) + NVML</text>
  <text x="618" y="264" fill="#334155" font-size="9.5" font-family="sans-serif">• Binary pinned by local RPC_SERVER_BIN</text>
  <text x="618" y="280" fill="#334155" font-size="9.5" font-family="sans-serif">• pynvml → nvidia-smi CSV fallback</text>
  <text x="618" y="296" fill="#334155" font-size="9.5" font-family="sans-serif">• Ring buffer (2000 lines) + SSE</text>

  <!-- Arrows -->
  <line x1="248" y1="168" x2="282" y2="168" stroke="#2563eb" stroke-width="2" marker-end="url(#arrow)" marker-start="url(#arrow)"/>
  <line x1="560" y1="168" x2="594" y2="168" stroke="#2563eb" stroke-width="2" marker-end="url(#arrow)" marker-start="url(#arrow)"/>
  <line x1="548" y1="268" x2="606" y2="268" stroke="#059669" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arrow-green)"/>
  <text x="577" y="261" text-anchor="middle" fill="#047857" font-size="8.5" font-weight="700" font-family="monospace">RPC</text>

  <!-- Bottom Standards Bar -->
  <rect x="12" y="334" width="836" height="46" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <text x="430" y="352" text-anchor="middle" fill="#0f172a" font-size="10.5" font-weight="700" font-family="sans-serif">
    Cross-Cutting Platform Standards
  </text>
  <rect x="26" y="358" width="250" height="16" rx="4" fill="#e0f2fe"/>
  <text x="151" y="370" text-anchor="middle" fill="#0369a1" font-size="9" font-weight="600" font-family="sans-serif">Uniform ErrorEnvelope (400 / 401 / 404 / 409 / 502)</text>
  <rect x="292" y="358" width="262" height="16" rx="4" fill="#dcfce7"/>
  <text x="423" y="370" text-anchor="middle" fill="#15803d" font-size="9" font-weight="600" font-family="sans-serif">No-Shell Subprocess Exec + modelPath Allowlist</text>
  <rect x="570" y="358" width="264" height="16" rx="4" fill="#fef3c7"/>
  <text x="702" y="370" text-anchor="middle" fill="#a16207" font-size="9" font-weight="600" font-family="sans-serif">16 Pytest (BE + E2E) + 8 Vitest (FE) + 4 OpenSpec</text>
</svg>
"""


def render_svg_docker_delivery() -> str:
    return """
<svg viewBox="0 0 860 250" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;">
  <defs>
    <marker id="arr4" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
    <marker id="arr4-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
    </marker>
  </defs>

  <!-- Top Docker Hub Registry -->
  <rect x="12" y="10" width="836" height="62" rx="8" fill="#0f172a"/>
  <text x="430" y="30" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700" font-family="sans-serif">
    Docker Hub Registry — Published via deploy/publish.sh &amp; GitHub Actions (docker-publish.yml)
  </text>
  <rect x="30" y="40" width="380" height="22" rx="4" fill="#1e3a8a"/>
  <text x="220" y="55" text-anchor="middle" fill="#dbeafe" font-size="9.5" font-family="monospace">
    &lt;ns&gt;/llamad-server:cuda12.8 (:latest) | :cuda12.4
  </text>
  <rect x="450" y="40" width="380" height="22" rx="4" fill="#065f46"/>
  <text x="640" y="55" text-anchor="middle" fill="#d1fae5" font-size="9.5" font-family="monospace">
    &lt;ns&gt;/llamad-portal:latest (Node 22 → Nginx 1.27)
  </text>

  <!-- Arrows down to hosts -->
  <line x1="220" y1="72" x2="220" y2="98" stroke="#2563eb" stroke-width="2" marker-end="url(#arr4)"/>
  <line x1="640" y1="72" x2="640" y2="98" stroke="#2563eb" stroke-width="2" marker-end="url(#arr4)"/>

  <!-- Coordinator Host -->
  <rect x="12" y="102" width="446" height="136" rx="8" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
  <rect x="12" y="102" width="446" height="26" rx="8" fill="#1d4ed8"/>
  <rect x="12" y="116" width="446" height="12" fill="#1d4ed8"/>
  <text x="235" y="119" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="700" font-family="sans-serif">
    Coordinator Host — docker compose --profile coordinator up -d (network_mode: host)
  </text>

  <rect x="24" y="138" width="198" height="88" rx="6" fill="#ffffff" stroke="#3b82f6" stroke-width="1"/>
  <text x="123" y="155" text-anchor="middle" fill="#1e3a8a" font-size="10" font-weight="700" font-family="sans-serif">llamad-portal (Nginx)</text>
  <text x="34" y="172" fill="#334155" font-size="8.8" font-family="monospace">listen ${PORTAL_PORT:-5173}</text>
  <text x="34" y="187" fill="#334155" font-size="8.8" font-family="monospace">/api/* → 127.0.0.1:8080</text>
  <text x="34" y="202" fill="#334155" font-size="8.8" font-family="monospace">proxy_buffering off (SSE)</text>
  <text x="34" y="217" fill="#475569" font-size="8.5" font-family="sans-serif">SPA fallback: try_files</text>

  <rect x="236" y="138" width="210" height="88" rx="6" fill="#ffffff" stroke="#10b981" stroke-width="1"/>
  <text x="341" y="155" text-anchor="middle" fill="#065f46" font-size="10" font-weight="700" font-family="sans-serif">llamad-coordinator (:8080)</text>
  <text x="246" y="172" fill="#334155" font-size="8.8" font-family="monospace">NVIDIA GPU + llama-server :8081+</text>
  <text x="246" y="187" fill="#334155" font-size="8.8" font-family="monospace">Vol: ./data → /app/data</text>
  <text x="246" y="202" fill="#334155" font-size="8.8" font-family="monospace">Vol: ollama/models (:ro)</text>
  <text x="246" y="217" fill="#475569" font-size="8.5" font-family="sans-serif">Pinned LLAMA_CPP_REF binaries</text>

  <!-- Worker Host -->
  <rect x="492" y="102" width="356" height="136" rx="8" fill="#fefce8" stroke="#eab308" stroke-width="1.5"/>
  <rect x="492" y="102" width="356" height="26" rx="8" fill="#a16207"/>
  <rect x="492" y="116" width="356" height="12" fill="#a16207"/>
  <text x="670" y="119" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="700" font-family="sans-serif">
    Worker GPU Host — --profile agent up -d (host net)
  </text>

  <rect x="506" y="138" width="328" height="88" rx="6" fill="#ffffff" stroke="#ca8a04" stroke-width="1"/>
  <text x="670" y="156" text-anchor="middle" fill="#854d0e" font-size="10" font-weight="700" font-family="sans-serif">llamad-agent (:9090) + rpc-server (:50052)</text>
  <text x="518" y="174" fill="#334155" font-size="9" font-family="monospace">command: ["agent"]  |  NVIDIA GPU passthrough</text>
  <text x="518" y="191" fill="#334155" font-size="9" font-family="monospace">LLAMAD_SERVER_TAG=cuda12.8 (R570+) or cuda12.4 (R550+)</text>
  <text x="518" y="208" fill="#475569" font-size="8.8" font-family="sans-serif">Same LLAMA_CPP_REF guarantees RPC wire parity across nodes</text>

  <!-- RPC Arrow between hosts -->
  <line x1="458" y1="182" x2="490" y2="182" stroke="#059669" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arr4-green)"/>
  <text x="474" y="175" text-anchor="middle" fill="#047857" font-size="8.5" font-weight="700" font-family="monospace">RPC</text>
</svg>
"""


def render_svg_openspec_flow() -> str:
    return """
<svg viewBox="0 0 860 120" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;">
  <defs>
    <marker id="arr2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
  </defs>
  <rect x="10" y="14" width="186" height="92" rx="8" fill="#f8fafc" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="103" y="36" text-anchor="middle" fill="#1e3a8a" font-size="11.5" font-weight="700" font-family="sans-serif">1. /opsx-explore</text>
  <text x="103" y="54" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">Analyze trade-offs,</text>
  <text x="103" y="68" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">architecture &amp; constraints</text>
  <rect x="26" y="79" width="154" height="18" rx="4" fill="#dbeafe"/>
  <text x="103" y="91" text-anchor="middle" fill="#1d4ed8" font-size="8.5" font-weight="700" font-family="sans-serif">Zero code edits</text>

  <line x1="196" y1="60" x2="222" y2="60" stroke="#2563eb" stroke-width="2" marker-end="url(#arr2)"/>

  <rect x="226" y="14" width="186" height="92" rx="8" fill="#f8fafc" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="319" y="36" text-anchor="middle" fill="#1e3a8a" font-size="11.5" font-weight="700" font-family="sans-serif">2. /opsx-propose</text>
  <text x="319" y="54" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">Author proposal, specs,</text>
  <text x="319" y="68" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">design &amp; verifiable tasks</text>
  <rect x="242" y="79" width="154" height="18" rx="4" fill="#dbeafe"/>
  <text x="319" y="91" text-anchor="middle" fill="#1d4ed8" font-size="8.5" font-weight="700" font-family="sans-serif">Planning in llamad-store</text>

  <line x1="412" y1="60" x2="438" y2="60" stroke="#2563eb" stroke-width="2" marker-end="url(#arr2)"/>

  <rect x="442" y="14" width="186" height="92" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>
  <text x="535" y="36" text-anchor="middle" fill="#065f46" font-size="11.5" font-weight="700" font-family="sans-serif">3. /opsx-apply</text>
  <text x="535" y="54" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">Implement tasks.md across</text>
  <text x="535" y="68" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">contracts, backend &amp; portal</text>
  <rect x="458" y="79" width="154" height="18" rx="4" fill="#d1fae5"/>
  <text x="535" y="91" text-anchor="middle" fill="#047857" font-size="8.5" font-weight="700" font-family="sans-serif">Code + Green test suites</text>

  <line x1="628" y1="60" x2="654" y2="60" stroke="#2563eb" stroke-width="2" marker-end="url(#arr2)"/>

  <rect x="658" y="14" width="192" height="92" rx="8" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
  <text x="754" y="36" text-anchor="middle" fill="#0f172a" font-size="11.5" font-weight="700" font-family="sans-serif">4. /opsx-archive</text>
  <text x="754" y="54" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">Sync delta specs to</text>
  <text x="754" y="68" text-anchor="middle" fill="#475569" font-size="9.5" font-family="sans-serif">openspec/specs/ + validate</text>
  <rect x="674" y="79" width="160" height="18" rx="4" fill="#e2e8f0"/>
  <text x="754" y="91" text-anchor="middle" fill="#334155" font-size="8.5" font-weight="700" font-family="sans-serif">Archived YYYY-MM-DD-*</text>
</svg>
"""


def render_svg_deployment_pipeline() -> str:
    return """
<svg viewBox="0 0 860 225" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;">
  <defs>
    <marker id="arr3" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
  </defs>

  <rect x="10" y="10" width="840" height="28" rx="6" fill="#1e3a8a"/>
  <text x="430" y="28" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="700" font-family="sans-serif">
    Distributed llama-server Deployment, /health Polling &amp; Real-Time SSE Broadcast Flow
  </text>

  <!-- Step 1 -->
  <rect x="14" y="52" width="146" height="96" rx="7" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.3"/>
  <text x="87" y="71" text-anchor="middle" fill="#1e40af" font-size="10.5" font-weight="700" font-family="sans-serif">1. Portal Modal</text>
  <text x="87" y="88" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">POST /preview-command</text>
  <text x="87" y="103" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">Sliders -ts 0.33,0.67</text>
  <text x="87" y="118" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">POST /api/v1/deployments</text>
  <text x="87" y="136" text-anchor="middle" fill="#1d4ed8" font-size="8.5" font-weight="700" font-family="monospace">201 Created</text>

  <line x1="160" y1="100" x2="178" y2="100" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr3)"/>

  <!-- Step 2 -->
  <rect x="182" y="52" width="154" height="96" rx="7" fill="#fefce8" stroke="#eab308" stroke-width="1.3"/>
  <text x="259" y="71" text-anchor="middle" fill="#854d0e" font-size="10.5" font-weight="700" font-family="sans-serif">2. Validation Guard</text>
  <text x="259" y="88" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">Path.resolve() allowlist</text>
  <text x="259" y="103" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">Active port conflict check</text>
  <text x="259" y="118" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">Build argv (no shell)</text>
  <text x="259" y="136" text-anchor="middle" fill="#b45309" font-size="8.5" font-weight="700" font-family="monospace">400 / 409 PORT_IN_USE</text>

  <line x1="336" y1="100" x2="354" y2="100" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr3)"/>

  <!-- Step 3 -->
  <rect x="358" y="52" width="154" height="96" rx="7" fill="#ecfdf5" stroke="#10b981" stroke-width="1.3"/>
  <text x="435" y="71" text-anchor="middle" fill="#065f46" font-size="10.5" font-weight="700" font-family="sans-serif">3. ManagedProcess</text>
  <text x="435" y="88" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">create_subprocess_exec</text>
  <text x="435" y="103" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">SQLite upsert (starting)</text>
  <text x="435" y="118" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">deque(maxlen=2000) logs</text>
  <text x="435" y="136" text-anchor="middle" fill="#047857" font-size="8.5" font-weight="700" font-family="monospace">RPC → ameno:50052</text>

  <line x1="512" y1="100" x2="530" y2="100" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr3)"/>

  <!-- Step 4 -->
  <rect x="534" y="52" width="154" height="96" rx="7" fill="#f8fafc" stroke="#64748b" stroke-width="1.3"/>
  <text x="611" y="71" text-anchor="middle" fill="#0f172a" font-size="10.5" font-weight="700" font-family="sans-serif">4. Background Poller</text>
  <text x="611" y="88" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">GET /health (2.5s tick)</text>
  <text x="611" y="103" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">503 → loading_model</text>
  <text x="611" y="118" text-anchor="middle" fill="#334155" font-size="9" font-family="sans-serif">200 → running</text>
  <text x="611" y="136" text-anchor="middle" fill="#334155" font-size="8.5" font-weight="700" font-family="monospace">Agent /agent/v1/status</text>

  <line x1="688" y1="100" x2="706" y2="100" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr3)"/>

  <!-- Step 5 -->
  <rect x="710" y="52" width="136" height="96" rx="7" fill="#0f172a"/>
  <text x="778" y="71" text-anchor="middle" fill="#67e8f9" font-size="10.5" font-weight="700" font-family="sans-serif">5. SSE EventHub</text>
  <text x="778" y="89" text-anchor="middle" fill="#e2e8f0" font-size="9" font-family="monospace">GET /api/v1/events</text>
  <text x="778" y="105" text-anchor="middle" fill="#93c5fd" font-size="8.5" font-family="monospace">node.metrics</text>
  <text x="778" y="119" text-anchor="middle" fill="#93c5fd" font-size="8.5" font-family="monospace">node.rpc_status</text>
  <text x="778" y="133" text-anchor="middle" fill="#6ee7b7" font-size="8.5" font-family="monospace">deployment.status</text>

  <!-- Bottom Fault Tolerance Box -->
  <rect x="14" y="164" width="832" height="48" rx="6" fill="#fef2f2" stroke="#ef4444" stroke-width="1.2"/>
  <text x="430" y="182" text-anchor="middle" fill="#991b1b" font-size="10" font-weight="700" font-family="sans-serif">
    Fault Isolation &amp; Graceful Degradation
  </text>
  <text x="430" y="200" text-anchor="middle" fill="#7f1d1d" font-size="9" font-family="sans-serif">
    Unreachable remote GPU agents yield HTTP 502 (AGENT_UNREACHABLE) and mark node offline without blocking healthy nodes. Startup PID reconciliation clears stale rows.
  </text>
</svg>
"""


def build_toc_html(page_map: dict[str, int]) -> str:
    rows: list[str] = []
    for sec in TOC_STRUCTURE:
        p = page_map.get(sec.anchor, 0)
        p_str = str(p) if p else "00"
        rows.append(
            f'<div class="toc-item toc-l1">'
            f'<a href="#{sec.anchor}">'
            f'<span class="toc-label">{html.escape(sec.number)} {html.escape(sec.title)}</span>'
            f'<span class="toc-dots"></span>'
            f'<span class="toc-num">{p_str}</span>'
            f'</a></div>'
        )
        for sub in sec.subsections:
            sp = page_map.get(sub.anchor, 0)
            sp_str = str(sp) if sp else "00"
            rows.append(
                f'<div class="toc-item toc-l2">'
                f'<a href="#{sub.anchor}">'
                f'<span class="toc-label">{html.escape(sub.number)} {html.escape(sub.title)}</span>'
                f'<span class="toc-dots"></span>'
                f'<span class="toc-num">{sp_str}</span>'
                f'</a></div>'
            )
    return "\n".join(rows)


def build_html(page_map: dict[str, int]) -> str:
    toc_html = build_toc_html(page_map)
    svg_arch = render_svg_architecture()
    svg_openspec = render_svg_openspec_flow()
    svg_pipeline = render_svg_deployment_pipeline()
    svg_docker = render_svg_docker_delivery()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Llamad Platform — Technical Architecture Documentation</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 16mm 14mm 18mm 14mm;
    @bottom-left {{
      content: "Llamad Platform — Technical Architecture Documentation";
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 8.5pt;
      color: #64748b;
      border-top: 0.5pt solid #cbd5e1;
      padding-top: 4pt;
      width: 100%;
    }}
    @bottom-right {{
      content: "Page " counter(page);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 8.5pt;
      color: #64748b;
      border-top: 0.5pt solid #cbd5e1;
      padding-top: 4pt;
    }}
  }}

  * {{ box-sizing: border-box; }}

  body {{
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 9.5pt;
    line-height: 1.5;
    color: #1e293b;
    background: #ffffff;
  }}

  /* Cover Page */
  .cover {{
    padding-top: 22mm;
    page-break-after: always;
  }}

  .cover-badge {{
    display: inline-block;
    background: #e0f2fe;
    color: #0369a1;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 5px 12px;
    border-radius: 999px;
    margin-bottom: 14px;
  }}

  .cover-title {{
    font-size: 27pt;
    font-weight: 800;
    line-height: 1.15;
    color: #0f172a;
    margin: 0 0 12px 0;
    letter-spacing: -0.02em;
  }}

  .cover-title .accent {{
    color: #2563eb;
  }}

  .cover-subtitle {{
    font-size: 11pt;
    line-height: 1.5;
    color: #475569;
    margin: 0 0 24px 0;
  }}

  .exec-box {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 4px solid #2563eb;
    border-radius: 8px;
    padding: 16px 18px;
    margin-bottom: 28px;
  }}

  .exec-box-title {{
    font-size: 8.5pt;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #1e3a8a;
    margin: 0 0 8px 0;
  }}

  .exec-box p {{
    margin: 0 0 8px 0;
    font-size: 9.3pt;
    color: #334155;
  }}

  .exec-box p:last-child {{
    margin-bottom: 0;
  }}

  .meta-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px 24px;
    border-top: 1px solid #e2e8f0;
    padding-top: 18px;
  }}

  .meta-label {{
    font-size: 7.5pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748b;
    margin-bottom: 3px;
  }}

  .meta-value {{
    font-size: 9.2pt;
    font-weight: 600;
    color: #0f172a;
  }}

  /* Table of Contents Page */
  .toc-page {{
    page-break-after: always;
  }}

  .toc-card {{
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 20px 24px;
    background: #fcfdff;
  }}

  .toc-title {{
    font-size: 16pt;
    font-weight: 800;
    color: #0f172a;
    margin: 0 0 16px 0;
  }}

  .toc-item a {{
    display: flex;
    align-items: baseline;
    text-decoration: none;
    color: inherit;
    padding: 2.5px 0;
  }}

  .toc-l1 {{
    margin-top: 7px;
    font-weight: 700;
    color: #1e3a8a;
    font-size: 9.6pt;
  }}

  .toc-l2 {{
    padding-left: 16px;
    color: #334155;
    font-size: 8.9pt;
  }}

  .toc-dots {{
    flex: 1;
    border-bottom: 1px dotted #cbd5e1;
    margin: 0 8px;
  }}

  .toc-item .toc-num {{
    font-variant-numeric: tabular-nums;
    font-weight: 700;
    color: #0f172a;
    min-width: 18px;
    text-align: right;
  }}

  .toc-note {{
    margin-top: 18px;
    padding-top: 12px;
    border-top: 1px solid #e2e8f0;
    font-size: 8.3pt;
    color: #475569;
  }}

  /* Sections */
  .section-start {{
    page-break-before: always;
  }}

  .section-banner {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #ffffff;
    border-radius: 8px;
    padding: 13px 18px;
    margin-bottom: 14px;
  }}

  .section-banner h1 {{
    margin: 0 0 3px 0;
    font-size: 14.5pt;
    font-weight: 800;
    letter-spacing: -0.01em;
  }}

  .section-banner p {{
    margin: 0;
    font-size: 8.8pt;
    color: #bfdbfe;
  }}

  h2 {{
    font-size: 11pt;
    font-weight: 700;
    color: #1e3a8a;
    margin: 16px 0 6px 0;
    page-break-after: avoid;
  }}

  p {{
    margin: 0 0 8px 0;
  }}

  ul {{
    margin: 4px 0 10px 0;
    padding-left: 18px;
  }}

  li {{
    margin-bottom: 4px;
  }}

  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 8.4pt;
    background: #f1f5f9;
    color: #0f172a;
    padding: 1px 4px;
    border-radius: 4px;
  }}

  pre.dark-code {{
    background: #0f172a;
    color: #e2e8f0;
    border-radius: 8px;
    padding: 12px 14px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 8pt;
    line-height: 1.45;
    overflow-x: hidden;
    white-space: pre-wrap;
    word-break: break-word;
    margin: 8px 0 12px 0;
    page-break-inside: avoid;
  }}

  pre.dark-code .cm {{ color: #7dd3fc; }}

  .diagram-card {{
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 10px;
    background: #ffffff;
    margin: 8px 0 6px 0;
    page-break-inside: avoid;
  }}

  .figure-caption {{
    text-align: center;
    font-style: italic;
    font-size: 8.3pt;
    color: #64748b;
    margin: 0 0 12px 0;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 14px 0;
    font-size: 8.5pt;
  }}

  th {{
    background: #0f172a;
    color: #ffffff;
    text-align: left;
    padding: 7px 9px;
    font-weight: 700;
    border: 1px solid #0f172a;
  }}

  td {{
    padding: 6.5px 9px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
  }}

  tr:nth-child(even) td {{
    background: #f8fafc;
  }}

  .method {{
    display: inline-block;
    font-family: monospace;
    font-weight: 700;
    font-size: 7.5pt;
    padding: 1.5px 6px;
    border-radius: 4px;
  }}
  .m-get {{ background: #dbeafe; color: #1d4ed8; }}
  .m-post {{ background: #dcfce7; color: #15803d; }}
  .m-put {{ background: #fef3c7; color: #b45309; }}
  .m-del {{ background: #fee2e2; color: #b91c1c; }}

  .callout {{
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-left: 4px solid #0284c7;
    border-radius: 8px;
    padding: 12px 15px;
    margin: 12px 0;
    page-break-inside: avoid;
  }}

  .callout-title {{
    font-size: 8.2pt;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #0369a1;
    margin: 0 0 5px 0;
  }}

  .callout p {{
    margin: 0;
    font-size: 8.8pt;
    color: #0c4a6e;
  }}
</style>
</head>
<body>

<!-- ==================== COVER PAGE ==================== -->
<section class="cover">
  <div class="cover-badge">LLAMAD PLATFORM • TECHNICAL DOCUMENTATION</div>
  <h1 class="cover-title">Technical Architecture of <span class="accent">Llamad Platform</span></h1>
  <p class="cover-subtitle">
    Distributed NVIDIA GPU Cluster Control Plane for <code>llama-server</code> &amp; <code>rpc-server</code>:
    Contract-First OpenAPI 3.1.0 + SSE Design, OpenSpec Spec-Driven Governance,
    Python / FastAPI Coordinator &amp; Node Agent, and React 19 Operator Portal.
  </p>

  <div class="exec-box">
    <div class="exec-box-title">Executive Summary</div>
    <p>
      <strong>Llamad Platform</strong> (<code>llamad</code>) is a distributed control plane designed to orchestrate
      multi-node LLM inference with <code>llama.cpp</code> (<code>llama-server</code> and <code>rpc-server</code>)
      across NVIDIA Linux GPU clusters. Built under strict <strong>Contract-First</strong> and
      <strong>Spec-Driven Development (SDD)</strong> governance via OpenSpec, it separates centralized specifications,
      OpenAPI contracts, and documentation (<code>llamad-store</code>) from clean implementation repositories
      (<code>llamad-server</code> and <code>llamad-portal</code>).
    </p>
    <p>
      The backend ships as a single Python 3.11+ / FastAPI package exposing two CLI entrypoints:
      <code>llamad-coordinator</code> (REST <code>/api/v1/*</code>, global SSE hub, SQLite persistence, Ollama/GGUF
      model discovery, and no-shell <code>llama-server</code> lifecycle) and <code>llamad-agent</code> (Bearer-protected
      <code>/agent/v1/*</code> API providing real-time <code>pynvml</code>/<code>nvidia-smi</code> telemetry and remote
      <code>rpc-server</code> control). The web operator portal in React 19 + TypeScript 5.7 delivers live VRAM gauges,
      proportional <code>-ts</code> tensor-split sliders, backend-validated command previews, and live SSE log drawers.
    </p>
  </div>

  <div class="meta-grid">
    <div>
      <div class="meta-label">Multi-Repo Organization</div>
      <div class="meta-value">llamad-store • llamad-server • llamad-portal</div>
    </div>
    <div>
      <div class="meta-label">Architectural Pattern</div>
      <div class="meta-value">Contract-First (OpenAPI 3.1.0 + SSE) + OpenSpec SDD</div>
    </div>
    <div>
      <div class="meta-label">Coordinator Control Plane</div>
      <div class="meta-value">Python 3.11+ • FastAPI • SQLite • HTTP :8080</div>
    </div>
    <div>
      <div class="meta-label">NVIDIA GPU Node Agent</div>
      <div class="meta-value">FastAPI • pynvml / nvidia-smi • Bearer Auth • HTTP :9090</div>
    </div>
    <div>
      <div class="meta-label">Web Operator Portal</div>
      <div class="meta-value">React 19 • TypeScript 5.7 • Vite 6 (:5173) • Tailwind CSS v4</div>
    </div>
    <div>
      <div class="meta-label">Verified Quality &amp; Specs</div>
      <div class="meta-value">4 OpenSpec Master Specs • 16 Pytest • 8 Vitest • Docker/Compose</div>
    </div>
  </div>
</section>

<!-- ==================== TABLE OF CONTENTS ==================== -->
<section class="toc-page">
  <div class="toc-card">
    <h1 class="toc-title">Table of Contents</h1>
    {toc_html}
    <div class="toc-note">
      <strong>Dual Navigation:</strong> Every item in this Table of Contents is a clickable internal link with its exact
      resolved page number. In addition, this PDF embeds a complete hierarchical <em>Document Outlines</em> bookmark tree
      configured with <code>/PageMode /UseOutlines</code> so your PDF viewer opens the navigation sidebar automatically.
    </div>
  </div>
</section>

<!-- ==================== SECTION 1 ==================== -->
<section id="sec-1" class="section-start">
  <div class="section-banner">
    <h1>1. Project Overview &amp; Global Architecture</h1>
    <p>High-level topology, contract-first multi-repo boundaries, and responsibility matrix across the Llamad ecosystem.</p>
  </div>

  <h2 id="sec-1-1">1.1 Architectural Principles &amp; Multi-Repo Separation</h2>
  <p>
    Operating large quantized LLMs (such as 70B models split across local and remote GPUs via <code>--rpc</code> and
    <code>-ts 0.33,0.67</code>) manually over SSH is error-prone and opaque. Llamad enforces six core architectural
    principles to keep specifications, backend execution, and frontend UX tightly aligned:
  </p>
  <ul>
    <li><strong>Contract-First &amp; Spec-Driven Governance:</strong> <code>llamad-store/contracts/openapi.yaml</code> defines all 24 public REST/SSE operations under <code>/api/v1/*</code>, validated against Pydantic v2 schemas in <code>llamad-server</code> and TypeScript types in <code>llamad-portal</code>.</li>
    <li><strong>Three-Piece Cluster Topology (Coordinator + GPU Agent + Portal):</strong> Browsers cannot spawn local binaries or read Ollama blobs, and <code>rpc-server</code> alone does not expose continuous GPU telemetry. Placing a lightweight FastAPI agent on each NVIDIA host unlocks live VRAM/temperature/utilization metrics and remote <code>rpc-server</code> lifecycle control.</li>
    <li><strong>In-Process Local Node Optimization:</strong> When a registered node sets <code>isLocal: true</code>, the coordinator reuses the exact same <code>RpcServerManager</code> and NVIDIA telemetry collector in-process, avoiding a redundant daemon on the coordinator host.</li>
    <li><strong>Zero-Shell Execution &amp; Allowlist Security:</strong> Both <code>llama-server</code> and <code>rpc-server</code> are spawned strictly with <code>asyncio.create_subprocess_exec(*argv)</code>. Model paths are resolved via <code>Path.resolve()</code> against <code>OLLAMA_MODELS_DIR</code> and <code>GGUF_MODELS_DIRS</code>, and agents never accept executable paths over HTTP.</li>
    <li><strong>Real-Time Unidirectional Telemetry via SSE:</strong> Server-Sent Events (<code>text/event-stream</code>) power both global cluster updates (<code>/api/v1/events</code>) and per-process log consoles (<code>/logs</code>), providing native browser reconnection without WebSocket complexity.</li>
    <li><strong>Uniform Error Contract:</strong> Every <code>4xx</code>/<code>5xx</code> failure across coordinator and agent returns <code>{{ "error": {{ "code", "message", "details" }} }}</code> (e.g., <code>PORT_IN_USE</code>, <code>AGENT_UNREACHABLE</code>, <code>MODEL_PATH_NOT_ALLOWED</code>).</li>
  </ul>

  <h2 id="sec-1-2">1.2 Global Architecture Diagram</h2>
  <div class="diagram-card">{svg_arch}</div>
  <p class="figure-caption">Figure 1.1: Global multi-repo architecture of Llamad Platform, showing contract-first governance, FastAPI coordinator/agent split, and React SSE portal.</p>

  <h2 id="sec-1-3">1.3 Repository Responsibility Matrix</h2>
  <table>
    <thead>
      <tr>
        <th style="width:18%">Repository</th>
        <th style="width:28%">Primary Contents</th>
        <th style="width:36%">Core Responsibility</th>
        <th style="width:18%">Port / Constraint</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><code>llamad-store</code></td>
        <td><code>contracts/openapi.yaml</code>, <code>openspec/</code>, <code>deploy/</code>, <code>docs/</code></td>
        <td>Centralized OpenSpec governance (4 master specs), authoritative OpenAPI 3.1.0 contract, profile-based Docker Compose bundle + local publisher, and technical PDF documentation.</td>
        <td>No runtime app code.<br/>Compose profiles</td>
      </tr>
      <tr>
        <td><code>llamad-server</code></td>
        <td><code>src/llamad/{'{'}agent,coordinator,runtime,schemas{'}'}</code>, <code>Dockerfile</code>, <code>build.sh</code>, CI workflow, <code>tests/</code></td>
        <td>Single Python/FastAPI package and self-contained multi-CUDA Docker image with two entrypoints: coordinator (<code>/api/v1</code>, SQLite, model scan, <code>llama-server</code>) and NVIDIA GPU agent (<code>/agent/v1</code>, <code>rpc-server</code>).</td>
        <td>Coordinator <code>:8080</code><br/>Agent <code>:9090</code><br/>RPC <code>:50052</code></td>
      </tr>
      <tr>
        <td><code>llamad-portal</code></td>
        <td><code>src/{'{'}api,hooks,components,views{'}'}</code>, <code>Dockerfile</code>, <code>nginx.conf.template</code>, CI workflow</td>
        <td>React 19 + TypeScript SPA and Nginx production container with unbuffered <code>/api/*</code> SSE proxying, 4 operator views, progressive deployment modal, and live log drawers.</td>
        <td>Dev/Prod <code>:5173</code> (proxies <code>/api</code> → <code>:8080</code>)</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- ==================== SECTION 2 ==================== -->
<section id="sec-2" class="section-start">
  <div class="section-banner">
    <h1>2. Project Folder Tree</h1>
    <p>Exact directory and module layout across the three sibling repositories under the <code>llamad/</code> workspace root.</p>
  </div>

  <h2 id="sec-2-1">2.1 Repository llamad-store (OpenSpec Governance, Contracts &amp; Docs)</h2>
  <pre class="dark-code">llamad/
├── README.md                              <span class="cm"># Root multi-repo guide and quickstart</span>
└── llamad-store/
    ├── .openspec-store/store.yaml         <span class="cm"># Standalone OpenSpec store metadata</span>
    ├── .agents/skills/openspec-*/SKILL.md <span class="cm"># Agentic OpenSpec skills (explore, propose, apply, sync, archive)</span>
    ├── contracts/
    │   └── openapi.yaml                   <span class="cm"># Authoritative OpenAPI 3.1.0 contract (24 endpoints, 118 $refs)</span>
    ├── deploy/
    │   ├── compose.yaml                   <span class="cm"># Host-networked Compose with `coordinator` &amp; `agent` profiles</span>
    │   ├── .env.example                   <span class="cm"># Documented Docker Hub, CUDA tag, token, model &amp; port variables</span>
    │   ├── publish.sh                     <span class="cm"># Local multi-variant &amp; --auto Docker Hub build/push script</span>
    │   └── README.md                      <span class="cm"># Docker Hub publishing and host deployment runbook</span>
    ├── docs/
    │   ├── generate_tech_pdf.py           <span class="cm"># Deterministic 2-pass PDF generator (HTML + SVG + Chrome + pypdf)</span>
    │   ├── doc-tech.html                  <span class="cm"># Generated HTML5/CSS3 source</span>
    │   └── doc-tech.pdf                   <span class="cm"># Final A4 technical manual with ToC &amp; Document Outlines</span>
    └── openspec/
        ├── config.yaml                    <span class="cm"># Schema configuration (spec-driven)</span>
        ├── specs/                         <span class="cm"># 4 validated master specifications</span>
        │   ├── cluster-rest-api/spec.md
        │   ├── gpu-node-agent/spec.md
        │   ├── cluster-web-portal/spec.md
        │   └── container-delivery/spec.md
        └── changes/archive/               <span class="cm"># Archived changes (rest-api, backend, portal, pdf, rename, docker-delivery)</span></pre>

  <h2 id="sec-2-2">2.2 Repository llamad-server (Coordinator &amp; NVIDIA GPU Agent)</h2>
  <pre class="dark-code">llamad-server/
├── Dockerfile                             <span class="cm"># Self-contained multi-stage CUDA + llama.cpp + Python 3.11 image</span>
├── .dockerignore                          <span class="cm"># Excludes .venv, data, caches, tests from build context</span>
├── build.sh                               <span class="cm"># Auto-detects host CUDA &amp; GPU compute_cap via nvidia-smi</span>
├── .github/workflows/docker-publish.yml   <span class="cm"># Matrix CI publishing :cuda12.8 (:latest) &amp; :cuda12.4 to Docker Hub</span>
├── pyproject.toml                         <span class="cm"># Hatchling package; scripts: llamad-coordinator, llamad-agent, llamad</span>
├── README.md                              <span class="cm"># Setup, env vars, uvicorn &amp; Docker build/run commands</span>
├── src/llamad/
│   ├── cli.py                             <span class="cm"># CLI entrypoints launching uvicorn factory apps</span>
│   ├── config.py                          <span class="cm"># CoordinatorSettings &amp; AgentSettings (pydantic-settings)</span>
│   ├── schemas/models.py                  <span class="cm"># Strict Pydantic v2 models aligned 1:1 with openapi.yaml</span>
│   ├── runtime/
│   │   ├── process.py                     <span class="cm"># ManagedProcess (exec without shell, 2000-line deque, SSE fan-out)</span>
│   │   ├── rpc_manager.py                 <span class="cm"># Idempotent rpc-server start/stop/restart &amp; log streaming</span>
│   │   └── gpu_nvidia.py                  <span class="cm"># pynvml collector with nvidia-smi CSV fallback</span>
│   ├── agent/
│   │   └── app.py                         <span class="cm"># FastAPI /agent/v1/* + constant-time Bearer token auth</span>
│   └── coordinator/
│       ├── errors.py                      <span class="cm"># ApiError → uniform ErrorEnvelope renderer</span>
│       ├── db.py                          <span class="cm"># Async SQLite (nodes, presets, deployments) + PID reconciliation</span>
│       ├── models_scan.py                 <span class="cm"># Ollama manifest/blob resolver + .gguf allowlist validator</span>
│       ├── agent_client.py                <span class="cm"># Remote httpx async client + local in-process adapter</span>
│       ├── events.py                      <span class="cm"># ClusterEventHub SSE broadcaster</span>
│       ├── deployments.py                 <span class="cm"># llama-server argv builder, 409 PORT_IN_USE, /health poller</span>
│       └── app.py                         <span class="cm"># FastAPI /api/v1/* + background telemetry/health loop</span>
└── tests/                                 <span class="cm"># 16 pytest tests (config, schemas, runtime, agent, db, scan, E2E)</span></pre>

  <h2 id="sec-2-3">2.3 Repository llamad-portal (React 19 Web Operator Portal)</h2>
  <pre class="dark-code">llamad-portal/
├── Dockerfile                             <span class="cm"># Multi-stage Node 22 build → Nginx 1.27 Alpine runtime</span>
├── nginx.conf.template                    <span class="cm"># SPA fallback + unbuffered /api/* SSE proxy (envsubst template)</span>
├── .dockerignore                          <span class="cm"># Excludes node_modules, dist, local env files</span>
├── .github/workflows/docker-publish.yml   <span class="cm"># CI workflow publishing &lt;ns&gt;/llamad-portal to Docker Hub</span>
├── package.json &amp; package-lock.json       <span class="cm"># React 19, TS 5.7, Vite 6, Tailwind CSS v4, Lucide, Vitest 3</span>
├── vite.config.ts                         <span class="cm"># Port 5173 + dev proxy /api → http://localhost:8080 + jsdom test</span>
├── README.md                              <span class="cm"># Dev server, VITE_API_BASE_URL, Docker, build &amp; test commands</span>
└── src/
    ├── main.tsx, App.tsx, index.css       <span class="cm"># Dark technical shell, 4-view navigation, live SSE indicator, toasts</span>
    ├── api/{'{'}types.ts, client.ts, client.test.ts{'}'}
    ├── hooks/{'{'}useClusterEvents.ts, useLogStream.ts, sse.test.tsx{'}'}
    ├── components/                        <span class="cm"># StatusBadge, GpuBar, LogDrawer, NewDeploymentModal, RegisterNodeModal, PresetEditorModal</span>
    ├── views/                             <span class="cm"># NodesView, DeploymentsView, ModelsView, PresetsView</span>
    └── App.test.tsx                       <span class="cm"># End-to-end UI tests (4 views, SSE updates, sliders, 409/502 errors)</span></pre>
</section>

<!-- ==================== SECTION 3 ==================== -->
<section id="sec-3" class="section-start">
  <div class="section-banner">
    <h1>3. Spec-Driven Governance &amp; Agentic Workflow (OpenSpec)</h1>
    <p>How Llamad separates durable behavior specifications, change planning, and verified multi-repo implementation.</p>
  </div>

  <h2 id="sec-3-1">3.1 Centralized Store vs. Implementation Repositories</h2>
  <p>
    All planning artifacts (<code>proposal.md</code>, delta <code>specs/</code>, <code>design.md</code>,
    <code>tasks.md</code>) and master specifications reside in <code>llamad-store/openspec/</code>, while
    <code>llamad-server</code> and <code>llamad-portal</code> remain clean, spec-free execution repositories.
    This guarantees that every feature begins with an explicit contract and testable acceptance scenarios before
    a single line of application code is written.
  </p>

  <h2 id="sec-3-2">3.2 Four-Phase Agentic Change Lifecycle</h2>
  <div class="diagram-card">{svg_openspec}</div>
  <p class="figure-caption">Figure 3.1: Four-phase OpenSpec lifecycle separating discovery/planning (explore, propose) from execution/archival (apply, archive).</p>
  <ul>
    <li><strong>Planning vs. Execution Boundary:</strong> <code>/opsx-explore</code> and <code>/opsx-propose</code> never modify source code, ensuring architectural decisions (such as Python/FastAPI stack, SQLite storage, and Bearer auth) are agreed upon upfront.</li>
    <li><strong>Verifiable Task Tracking:</strong> Every task in <code>tasks.md</code> declares a concrete verification command (<code>pytest</code>, <code>vitest</code>, <code>tsc -b &amp;&amp; vite build</code>, or OpenAPI schema validation) before being marked complete.</li>
    <li><strong>Atomic Spec Synchronization on Archive:</strong> Archiving merges delta requirements into <code>openspec/specs/&lt;capability&gt;/spec.md</code> and validates the entire store with <code>openspec validate --specs</code>.</li>
  </ul>

  <h2 id="sec-3-3">3.3 Master Specifications &amp; Archived Changes</h2>
  <table>
    <thead>
      <tr>
        <th style="width:24%">Master Spec (<code>openspec/specs/</code>)</th>
        <th style="width:46%">Functional Coverage</th>
        <th style="width:30%">Archived Change</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><code>cluster-rest-api</code></td>
        <td>Public HTTP/REST v1 (<code>/api/v1/*</code>) and SSE contract for GPU nodes, <code>rpc-server</code>, Ollama/GGUF models, <code>llama-server</code> deployments, presets, and uniform <code>ErrorEnvelope</code>.</td>
        <td><code>2026-12-18-rest-api-contract</code></td>
      </tr>
      <tr>
        <td><code>gpu-node-agent</code></td>
        <td>Internal <code>/agent/v1/*</code> contract on NVIDIA Linux nodes: constant-time Bearer token auth, live GPU telemetry, controlled <code>rpc-server</code> lifecycle, and SSE log streaming.</td>
        <td><code>2026-12-18-backend-fastapi</code></td>
      </tr>
      <tr>
        <td><code>cluster-web-portal</code></td>
        <td>Four-view operator SPA, live <code>/api/v1/events</code> synchronization, progressive deployment modal with <code>-ts</code> sliders &amp; preview, and real-time SSE log drawers.</td>
        <td><code>2026-12-18-frontend-portal</code></td>
      </tr>
      <tr>
        <td><code>container-delivery</code></td>
        <td>Self-contained multi-CUDA server image, Nginx SSE portal image, local + GitHub Actions Docker Hub publishing, and profile-based host-networked Docker Compose deployment.</td>
        <td><code>2026-12-22-docker-delivery</code></td>
      </tr>
    </tbody>
  </table>
</section>

<!-- ==================== SECTION 4 ==================== -->
<section id="sec-4" class="section-start">
  <div class="section-banner">
    <h1>4. Contracts, Persistence &amp; Backend Design (llamad-server)</h1>
    <p>OpenAPI 3.1.0 public endpoints, authenticated internal agent API, SQLite persistence, and security guardrails.</p>
  </div>

  <h2 id="sec-4-1">4.1 Public Coordinator REST &amp; SSE Contract (/api/v1)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:11%">Method</th>
        <th style="width:35%">Endpoint</th>
        <th style="width:54%">Behavior &amp; HTTP Status Codes</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><span class="method m-get">GET</span> <span class="method m-post">POST</span></td>
        <td><code>/api/v1/nodes</code></td>
        <td>List registered GPU nodes with live telemetry (<code>200</code>) or register a new node (<code>201</code> / <code>400</code> / <code>409</code>).</td>
      </tr>
      <tr>
        <td><span class="method m-get">GET</span> <span class="method m-del">DEL</span></td>
        <td><code>/api/v1/nodes/{'{'}id{'}'}</code></td>
        <td>Inspect a single node's telemetry &amp; RPC state (<code>200</code> / <code>404</code>) or remove it (<code>204</code> / <code>404</code>).</td>
      </tr>
      <tr>
        <td><span class="method m-post">POST</span> <span class="method m-get">GET</span></td>
        <td><code>/api/v1/nodes/{'{'}id{'}'}/rpc/{'{'}start|stop|restart|logs{'}'}</code></td>
        <td>Control <code>rpc-server</code> on local or remote GPU node (<code>200</code> / <code>404</code> / <code>502 AGENT_UNREACHABLE</code>) and stream SSE logs (<code>text/event-stream</code>).</td>
      </tr>
      <tr>
        <td><span class="method m-get">GET</span> <span class="method m-post">POST</span></td>
        <td><code>/api/v1/models</code>, <code>/api/v1/models/scan</code></td>
        <td>List discovered Ollama manifests/blobs and <code>.gguf</code> files or trigger an immediate directory rescan (<code>200</code>).</td>
      </tr>
      <tr>
        <td><span class="method m-post">POST</span></td>
        <td><code>/api/v1/deployments/preview-command</code></td>
        <td>Validate configuration and return exact <code>llama-server</code> command string and <code>argv</code> array without spawning (<code>200</code> / <code>400</code>).</td>
      </tr>
      <tr>
        <td><span class="method m-get">GET</span> <span class="method m-post">POST</span></td>
        <td><code>/api/v1/deployments</code></td>
        <td>List deployments (<code>200</code>) or launch <code>llama-server</code> (<code>201</code> in <code>starting</code> state; <code>409 PORT_IN_USE</code> on conflict).</td>
      </tr>
      <tr>
        <td><span class="method m-post">POST</span> <span class="method m-del">DEL</span> <span class="method m-get">GET</span></td>
        <td><code>/api/v1/deployments/{'{'}id{'}'}/{'{'}stop|restart|logs{'}'}</code></td>
        <td>Stop or restart deployment (<code>200</code>), delete stopped deployment (<code>204</code> / <code>409</code>), or stream stdout/stderr via SSE.</td>
      </tr>
      <tr>
        <td><span class="method m-get">GET</span> <span class="method m-post">POST</span> <span class="method m-put">PUT</span> <span class="method m-del">DEL</span></td>
        <td><code>/api/v1/presets</code>, <code>/api/v1/presets/{'{'}id{'}'}</code></td>
        <td>Full CRUD persistence for reusable <code>llama-server</code> deployment configurations (<code>200</code> / <code>201</code> / <code>204</code> / <code>404</code> / <code>409</code>).</td>
      </tr>
      <tr>
        <td><span class="method m-get">GET</span></td>
        <td><code>/api/v1/events</code></td>
        <td>Global SSE channel emitting <code>node.metrics</code>, <code>node.rpc_status</code>, and <code>deployment.status</code> events in real time.</td>
      </tr>
    </tbody>
  </table>

  <h2 id="sec-4-2">4.2 Internal GPU Node Agent Contract (/agent/v1)</h2>
  <p>
    Every endpoint on <code>llamad-agent</code> requires <code>Authorization: Bearer &lt;AGENT_TOKEN&gt;</code> verified via
    <code>hmac.compare_digest</code> (returning HTTP <code>401 UNAUTHORIZED</code> on mismatch):
  </p>
  <table>
    <thead>
      <tr>
        <th style="width:12%">Method</th>
        <th style="width:32%">Endpoint</th>
        <th style="width:56%">Contract &amp; Operational Semantics</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><span class="method m-get">GET</span></td>
        <td><code>/agent/v1/status</code></td>
        <td>Returns <code>{'{'} rpc: RpcStatus, gpus: GpuTelemetry[] {'}'}</code>; degrades gracefully to <code>gpus: []</code> if no GPU is detected.</td>
      </tr>
      <tr>
        <td><span class="method m-post">POST</span></td>
        <td><code>/agent/v1/rpc/{'{'}start|stop|restart{'}'}</code></td>
        <td>Idempotent start (returns existing PID if running), clean SIGTERM/SIGKILL stop, and restart using local <code>RPC_SERVER_BIN</code>.</td>
      </tr>
      <tr>
        <td><span class="method m-get">GET</span></td>
        <td><code>/agent/v1/rpc/logs?tail=100</code></td>
        <td>Replays up to <code>tail</code> buffered log lines and streams live <code>stdout</code>/<code>stderr</code> frames over <code>text/event-stream</code>.</td>
      </tr>
    </tbody>
  </table>

  <h2 id="sec-4-3">4.3 SQLite Schema, Startup Reconciliation &amp; Execution Security</h2>
  <div class="callout">
    <div class="callout-title">Security &amp; Persistence Guardrails</div>
    <p>
      <strong>SQLite (<code>DB_PATH</code>):</strong> Stores <code>nodes</code>, <code>presets</code>, and <code>deployments</code>
      atomically via <code>aiosqlite</code>. On startup, <code>reconcile_stale_deployments()</code> checks persisted PIDs with
      <code>os.kill(pid, 0)</code> and marks vanished processes as <code>stopped</code>.<br/>
      <strong>Path &amp; Exec Safety:</strong> <code>ModelCatalog.validate_model_path()</code> resolves symlinks and rejects any
      <code>modelPath</code> outside <code>OLLAMA_MODELS_DIR</code> or <code>GGUF_MODELS_DIRS</code> with HTTP <code>400 MODEL_PATH_NOT_ALLOWED</code>.
      Subprocesses are never invoked through a shell.
    </p>
  </div>
</section>

<!-- ==================== SECTION 5 ==================== -->
<section id="sec-5" class="section-start">
  <div class="section-banner">
    <h1>5. Distributed GPU Telemetry, Deployment Lifecycle &amp; SSE Flow</h1>
    <p>How commands, health transitions, ring-buffered logs, and live NVIDIA metrics flow end-to-end across the cluster.</p>
  </div>

  <h2 id="sec-5-1">5.1 End-to-End Deployment &amp; Telemetry Pipeline Diagram</h2>
  <div class="diagram-card">{svg_pipeline}</div>
  <p class="figure-caption">Figure 5.1: End-to-end execution flow from portal deployment submission through no-shell process spawning, /health polling, and SSE broadcast.</p>

  <h2 id="sec-5-2">5.2 Process Lifecycle, /health Polling &amp; Ring-Buffer Logs</h2>
  <ul>
    <li><strong>Command Mapping:</strong> <code>DeploymentManager.build_command()</code> translates structured JSON into explicit <code>llama-server</code> flags: <code>-m</code>, <code>--rpc</code> (comma-separated remote <code>host:rpcPort</code> entries), <code>-ngl</code>, <code>-sm</code>, <code>-ts</code>, <code>-c</code>, <code>-fa</code>, <code>-ctk</code>, <code>-ctv</code>, <code>--host</code>, <code>--port</code>, and validated <code>extraArgs</code>.</li>
    <li><strong>Non-Blocking Loading Detection:</strong> Loading a 70B model across distributed GPUs can take several minutes. While <code>llama-server</code> responds HTTP <code>503</code> on <code>GET /health</code>, the coordinator transitions the deployment to <code>loading_model</code>; once <code>200 OK</code> arrives, it promotes it to <code>running</code> and emits <code>deployment.status</code> over SSE.</li>
    <li><strong>Bounded Log Streaming:</strong> Each <code>ManagedProcess</code> reads <code>stdout</code> and <code>stderr</code> concurrently into a <code>collections.deque(maxlen=2000)</code> ring buffer and fans out new lines to active SSE queues without risking unbounded RAM growth.</li>
  </ul>

  <h2 id="sec-5-3">5.3 NVIDIA Telemetry Strategy (pynvml + nvidia-smi Fallback)</h2>
  <p>
    <code>src/llamad/runtime/gpu_nvidia.py</code> queries GPU index, model name, total/used/free VRAM (MB), temperature (°C),
    and GPU utilization (%) using <code>nvidia-ml-py</code> (<code>pynvml</code>) directly in memory to avoid spawning
    subprocesses every 2.5 seconds. If NVML initialization fails, it transparently falls back to parsing
    <code>nvidia-smi --query-gpu=... --format=csv,noheader,nounits</code>, and degrades cleanly to an empty list on CPU-only hosts.
  </p>
</section>

<!-- ==================== SECTION 6 ==================== -->
<section id="sec-6" class="section-start">
  <div class="section-banner">
    <h1>6. Web Operator Portal (llamad-portal)</h1>
    <p>React 19 + TypeScript operator console with live SSE synchronization, visual tensor-split controls, and real-time logs.</p>
  </div>

  <h2 id="sec-6-1">6.1 Typed API Layer, SSE Hooks &amp; Vite Development Proxy</h2>
  <ul>
    <li><strong>Contract-Aligned API Client:</strong> <code>src/api/types.ts</code> and <code>src/api/client.ts</code> cover all 24 endpoints and normalize error responses into <code>ApiClientError(status, code, message, details)</code> so UI components surface actionable messages like <code>PORT_IN_USE</code> or <code>AGENT_UNREACHABLE</code>.</li>
    <li><strong>Live Event Hooks:</strong> <code>useClusterEvents()</code> maintains a persistent <code>EventSource('/api/v1/events')</code> connection, updating node VRAM bars, RPC badges, and deployment statuses in place, and automatically refreshes the full snapshot upon reconnection. <code>useLogStream()</code> manages a bounded 1000-line SSE log buffer and closes cleanly on drawer unmount.</li>
    <li><strong>Zero-CORS Dev Proxy:</strong> <code>vite.config.ts</code> proxies <code>/api/*</code> to <code>http://localhost:8080</code> during development; production builds support <code>VITE_API_BASE_URL</code>.</li>
  </ul>

  <h2 id="sec-6-2">6.2 Four Primary Views &amp; Progressive Deployment Modal</h2>
  <table>
    <thead>
      <tr>
        <th style="width:24%">UI Module</th>
        <th style="width:30%">Key Files</th>
        <th style="width:46%">Operator Capabilities</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>GPU Nodes View</strong></td>
        <td><code>NodesView.tsx</code>, <code>GpuBar.tsx</code>, <code>RegisterNodeModal.tsx</code></td>
        <td>Live per-GPU VRAM progress bars, temperature &amp; utilization indicators, node registration/removal, <code>rpc-server</code> Start/Stop/Restart, and SSE log drawer.</td>
      </tr>
      <tr>
        <td><strong>Deployments View</strong></td>
        <td><code>DeploymentsView.tsx</code>, <code>StatusBadge.tsx</code>, <code>LogDrawer.tsx</code></td>
        <td>Active/stopped deployment cards with status badges, split summary, one-click <code>endpointUrl</code> copy/open, Stop/Restart/Delete actions, and monospace SSE logs.</td>
      </tr>
      <tr>
        <td><strong>Models &amp; Presets Views</strong></td>
        <td><code>ModelsView.tsx</code>, <code>PresetsView.tsx</code>, <code>PresetEditorModal.tsx</code></td>
        <td>Unified Ollama + GGUF model table with Rescan and quick-deploy prefill; full preset CRUD and one-click preset loading into the deployment modal.</td>
      </tr>
      <tr>
        <td><strong>New Deployment Modal</strong></td>
        <td><code>NewDeploymentModal.tsx</code></td>
        <td>Progressive 4-step form (Model → Nodes &amp; proportional <code>-ts</code> sliders with Normalize → Network &amp; Context → Collapsible Optimization), debounced <code>/preview-command</code> pane, Save as Preset, and inline <code>409 PORT_IN_USE</code> alerts.</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- ==================== SECTION 7 ==================== -->
<section id="sec-7" class="section-start">
  <div class="section-banner">
    <h1>7. Tech Stack &amp; Complete Dependencies Matrix</h1>
    <p>Exact runtime libraries, build tooling, testing frameworks, and verified quality status across the platform.</p>
  </div>

  <h2 id="sec-7-1">7.1 Backend Dependencies (llamad-server)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:28%">Package</th>
        <th style="width:16%">Version</th>
        <th style="width:14%">Scope</th>
        <th style="width:42%">Role in llamad-server</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><code>fastapi</code> + <code>uvicorn[standard]</code></td>
        <td><code>&gt;=0.115</code> / <code>&gt;=0.32</code></td>
        <td>Runtime</td>
        <td>Async ASGI framework and HTTP/SSE server for both Coordinator and Agent apps.</td>
      </tr>
      <tr>
        <td><code>pydantic</code> + <code>pydantic-settings</code></td>
        <td><code>&gt;=2.10</code> / <code>&gt;=2.6</code></td>
        <td>Runtime</td>
        <td>Strict schema validation aligned to OpenAPI 3.1.0 and <code>.env</code> / environment config.</td>
      </tr>
      <tr>
        <td><code>httpx</code></td>
        <td><code>&gt;=0.28.0</code></td>
        <td>Runtime</td>
        <td>Async HTTP/SSE client for Coordinator ↔ Agent communication and <code>/health</code> polling.</td>
      </tr>
      <tr>
        <td><code>aiosqlite</code></td>
        <td><code>&gt;=0.20.0</code></td>
        <td>Runtime</td>
        <td>Zero-infrastructure async SQLite persistence for nodes, presets, and deployments.</td>
      </tr>
      <tr>
        <td><code>nvidia-ml-py</code></td>
        <td><code>&gt;=12.560.30</code></td>
        <td>Runtime</td>
        <td>Direct NVML Python bindings for low-overhead NVIDIA GPU telemetry on Linux.</td>
      </tr>
      <tr>
        <td><code>pytest</code> + <code>pytest-asyncio</code> + <code>pyyaml</code></td>
        <td><code>&gt;=8.3</code> / <code>&gt;=0.24</code></td>
        <td>Test (BE)</td>
        <td>16 unit and ASGI end-to-end tests including OpenAPI example schema verification.</td>
      </tr>
    </tbody>
  </table>

  <h2 id="sec-7-2">7.2 Frontend Dependencies (llamad-portal)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:30%">Package</th>
        <th style="width:16%">Version</th>
        <th style="width:14%">Scope</th>
        <th style="width:40%">Role in llamad-portal</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><code>react</code> + <code>react-dom</code></td>
        <td><code>^19.0.0</code></td>
        <td>Runtime</td>
        <td>Component and hook engine for the 4-view operator SPA.</td>
      </tr>
      <tr>
        <td><code>typescript</code> + <code>vite</code></td>
        <td><code>^5.7.3</code> / <code>^6.1.0</code></td>
        <td>Build</td>
        <td>Strict type checking (<code>tsc -b</code>), fast HMR dev server with <code>/api</code> proxy, and production bundling.</td>
      </tr>
      <tr>
        <td><code>tailwindcss</code> + <code>@tailwindcss/vite</code></td>
        <td><code>^4.0.6</code></td>
        <td>Styling</td>
        <td>Dark technical utility-first styling natively integrated with Vite.</td>
      </tr>
      <tr>
        <td><code>lucide-react</code></td>
        <td><code>^0.475.0</code></td>
        <td>UI Icons</td>
        <td>Lightweight crisp SVG icons for telemetry gauges, controls, and navigation.</td>
      </tr>
      <tr>
        <td><code>vitest</code> + <code>@testing-library/react</code> + <code>jsdom</code></td>
        <td><code>^3.0.5</code> / <code>^16.2.0</code></td>
        <td>Test (FE)</td>
        <td>8 unit and interactive component tests covering API client, SSE hooks, views, and modals.</td>
      </tr>
    </tbody>
  </table>

  <h2 id="sec-7-3">7.3 Runtime Requirements &amp; Verified Quality Suites</h2>
  <table>
    <thead>
      <tr>
        <th style="width:26%">Verification Layer</th>
        <th style="width:24%">Tooling</th>
        <th style="width:50%">Verified Status</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>OpenSpec Store</strong></td>
        <td><code>openspec validate --specs</code></td>
        <td>4/4 master specs passing (<code>cluster-rest-api</code>, <code>gpu-node-agent</code>, <code>cluster-web-portal</code>, <code>container-delivery</code>); 118 OpenAPI <code>$ref</code>s and 21 schema examples verified.</td>
      </tr>
      <tr>
        <td><strong>Backend Suite</strong></td>
        <td><code>uv run pytest -v</code></td>
        <td>16/16 tests passing (config, OpenAPI schema parity, process/RPC runtime, NVML/CSV fallback, SQLite reconciliation, Ollama/GGUF scan, full ASGI E2E).</td>
      </tr>
      <tr>
        <td><strong>Frontend &amp; Container Delivery</strong></td>
        <td><code>npm test</code>, <code>docker build</code>, <code>docker compose config</code></td>
        <td>8/8 Vitest tests passing; portal Docker image built and verified with <code>nginx -t</code> + <code>envsubst</code>; both Compose profiles and CI workflows validated.</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- ==================== SECTION 8 ==================== -->
<section id="sec-8" class="section-start">
  <div class="section-banner">
    <h1>8. Containerized Delivery, Docker Hub &amp; Compose</h1>
    <p>Self-contained multi-CUDA server image, Nginx SSE portal image, dual Docker Hub publishing, and profile-based Compose deployment.</p>
  </div>

  <div class="diagram-card">{svg_docker}</div>
  <p class="figure-caption">Figure 8.1: Container delivery architecture from Docker Hub images to coordinator and remote GPU worker hosts via Compose profiles.</p>

  <h2 id="sec-8-1">8.1 Self-Contained Multi-CUDA Server Image (llamad-server)</h2>
  <p>
    Because <code>llama.cpp</code>'s RPC wire protocol is unversioned and breaks across mismatched builds,
    <code>llamad-server/Dockerfile</code> compiles both <code>llama-server</code> and <code>rpc-server</code> from the same
    pinned <code>ARG LLAMA_CPP_REF</code> (default <code>b13608</code>) with <code>-DGGML_CUDA=ON -DGGML_RPC=ON</code> and
    packages them alongside Python 3.11+ (<code>uv</code>) in a single runtime image supporting both
    <code>ENTRYPOINT ["llamad"]</code> modes (<code>coordinator</code> default, or <code>agent</code>).
  </p>
  <table>
    <thead>
      <tr>
        <th style="width:20%">Image Tag</th>
        <th style="width:18%">CUDA Base</th>
        <th style="width:26%"><code>CUDA_ARCHS</code></th>
        <th style="width:36%">Target NVIDIA Hosts</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><code>:cuda12.8</code>, <code>:latest</code></td>
        <td><code>12.8.1</code></td>
        <td><code>75;80;86;89;90;120</code></td>
        <td>Drivers <code>&gt;= 570</code>; native Blackwell RTX 5090 (<code>sm_120</code>) plus Turing, Ampere, Ada, and Hopper GPUs.</td>
      </tr>
      <tr>
        <td><code>:cuda12.4</code></td>
        <td><code>12.4.1</code></td>
        <td><code>75;80;86;89;90</code></td>
        <td>Heterogeneous worker nodes running older NVIDIA drivers (<code>&gt;= 550</code>) with identical RPC protocol parity.</td>
      </tr>
    </tbody>
  </table>
  <p>
    For fast zero-flag local builds, <code>llamad-server/build.sh</code> inspects <code>nvidia-smi</code> to detect the host
    driver's maximum CUDA version and local GPU <code>compute_cap</code> (e.g., <code>CUDA 13.0</code> + <code>120</code> on an
    RTX 5090 → <code>CUDA_VERSION=12.8.1</code>, <code>CUDA_ARCHS=120</code>), with <code>--portable</code> available to
    compile the full multi-GPU architecture list for cluster distribution.
  </p>

  <h2 id="sec-8-2">8.2 Production Portal Image &amp; Unbuffered SSE Proxy (llamad-portal)</h2>
  <p>
    <code>llamad-portal/Dockerfile</code> uses a two-stage build (<code>node:22-alpine</code> → <code>nginx:1.27-alpine</code>)
    to serve the static Vite bundle and proxy <code>/api/*</code> to the coordinator via
    <code>nginx.conf.template</code> (rendered at container boot by Nginx's built-in <code>envsubst</code> using
    <code>NGINX_ENVSUBST_FILTER="^(PORTAL_PORT|COORDINATOR_UPSTREAM)$"</code>):
  </p>
  <ul>
    <li><strong>Runtime-Configurable Endpoints:</strong> <code>PORTAL_PORT</code> (default <code>5173</code>) and <code>COORDINATOR_UPSTREAM</code> (default <code>http://127.0.0.1:8080</code>) require zero frontend rebuilds when ports change.</li>
    <li><strong>Real-Time SSE Streaming:</strong> <code>location /api/</code> enforces <code>proxy_http_version 1.1</code>, <code>proxy_set_header Connection ""</code>, <code>proxy_buffering off</code>, <code>proxy_cache off</code>, and <code>proxy_read_timeout 3600s</code> so <code>/api/v1/events</code> and log streams deliver frames immediately.</li>
    <li><strong>SPA Routing:</strong> <code>location /</code> applies <code>try_files $uri $uri/ /index.html</code> for client-side routes.</li>
  </ul>

  <h2 id="sec-8-3">8.3 Docker Hub Publishing (Local publish.sh &amp; GitHub Actions CI)</h2>
  <ul>
    <li><strong>Local Publisher (<code>llamad-store/deploy/publish.sh</code>):</strong> Builds and pushes <code>&lt;DOCKERHUB_NAMESPACE&gt;/llamad-server</code> (<code>:cuda12.8</code>, <code>:latest</code>, <code>:cuda12.4</code>) and <code>&lt;DOCKERHUB_NAMESPACE&gt;/llamad-portal</code> (<code>:latest</code>). Supports <code>--auto</code> (host <code>nvidia-smi</code> auto-detection), <code>--version &lt;ver&gt;</code>, <code>--cuda-variants</code>, <code>--server-only</code>, <code>--portal-only</code>, and <code>--no-push</code>.</li>
    <li><strong>GitHub Actions CI (<code>.github/workflows/docker-publish.yml</code>):</strong> Present in both <code>llamad-server</code> (matrix over <code>cuda12.8</code> and <code>cuda12.4</code> with runner disk cleanup and GHA Buildx cache) and <code>llamad-portal</code>. Triggered on <code>v*</code> tags and <code>workflow_dispatch</code> using <code>secrets.DOCKERHUB_USERNAME</code> and <code>secrets.DOCKERHUB_TOKEN</code>.</li>
  </ul>

  <h2 id="sec-8-4">8.4 Profile-Based Host-Networked Docker Compose (llamad-store/deploy)</h2>
  <p>
    <code>llamad-store/deploy/compose.yaml</code> (paired with <code>.env.example</code>) uses <code>network_mode: host</code>
    so dynamically spawned <code>llama-server</code> ports (<code>8081+</code>) are immediately reachable without port-range
    mappings and high-bandwidth RPC tensor traffic (<code>:50052</code>) incurs zero Docker bridge NAT overhead:
  </p>
  <pre class="dark-code"><span class="cm"># 1. Prepare environment from template (set DOCKERHUB_NAMESPACE, AGENT_TOKEN, LLAMAD_SERVER_TAG)</span>
cd llamad-store/deploy &amp;&amp; cp .env.example .env

<span class="cm"># 2. Coordinator host (starts llamad-coordinator + llamad-portal with GPU, SQLite &amp; models volumes)</span>
docker compose --profile coordinator pull &amp;&amp; docker compose --profile coordinator up -d

<span class="cm"># 3. Remote GPU worker host (starts only llamad-agent + rpc-server with NVIDIA GPU passthrough)</span>
docker compose --profile agent pull &amp;&amp; docker compose --profile agent up -d

<span class="cm"># 4. Local Docker Hub publishing (all portable variants, or --auto for host-detected CUDA/GPU)</span>
./publish.sh --namespace &lt;youruser&gt; --version 0.1.0</pre>
</section>

<!-- ==================== SECTION 9 ==================== -->
<section id="sec-9" class="section-start">
  <div class="section-banner">
    <h1>9. Local Startup Guide, Verification &amp; PDF Regeneration</h1>
    <p>Step-by-step operational runbook to boot GPU agents, the coordinator, the React portal, and automated test suites.</p>
  </div>

  <h2 id="sec-9-1">9.1 Prerequisites &amp; Environment Variables</h2>
  <p>
    <strong>Prerequisites:</strong> Linux hosts with NVIDIA drivers (<code>nvidia-smi</code> / NVML), compiled
    <code>llama.cpp</code> binaries (<code>llama-server</code> and <code>rpc-server</code>), Python 3.11+ with
    <code>uv</code>, and Node.js 20+ with <code>npm</code>.
  </p>
  <table>
    <thead>
      <tr>
        <th style="width:28%">Variable</th>
        <th style="width:20%">Applies To</th>
        <th style="width:52%">Purpose &amp; Default</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><code>AGENT_TOKEN</code></td>
        <td>Coordinator &amp; Agent</td>
        <td>Shared secret for <code>Authorization: Bearer &lt;token&gt;</code> on <code>/agent/v1/*</code> (must match across cluster).</td>
      </tr>
      <tr>
        <td><code>LLAMA_SERVER_BIN</code></td>
        <td>Coordinator</td>
        <td>Path to <code>llama-server</code> executable (default <code>./build/bin/llama-server</code>).</td>
      </tr>
      <tr>
        <td><code>RPC_SERVER_BIN</code></td>
        <td>Coordinator &amp; Agent</td>
        <td>Path to <code>rpc-server</code> executable pinned locally on each host (default <code>./build/bin/rpc-server</code>).</td>
      </tr>
      <tr>
        <td><code>OLLAMA_MODELS_DIR</code> / <code>GGUF_MODELS_DIRS</code></td>
        <td>Coordinator</td>
        <td>Ollama root (default <code>/usr/share/ollama/.ollama/models</code>) and colon-separated <code>.gguf</code> allowlist directories.</td>
      </tr>
      <tr>
        <td><code>DB_PATH</code> / <code>VITE_API_BASE_URL</code></td>
        <td>Coordinator / Portal</td>
        <td>SQLite database path (default <code>./data/llamad.db</code>) and optional production API base URL for the portal.</td>
      </tr>
    </tbody>
  </table>

  <h2 id="sec-9-2">9.2 Starting GPU Agents, Coordinator &amp; Web Portal</h2>
  <pre class="dark-code"><span class="cm"># Terminal 1 (on each remote NVIDIA GPU node, e.g. ameno.edv.uniovi.es)</span>
cd llamad-server &amp;&amp; uv sync
AGENT_TOKEN="cluster-secret" \
RPC_SERVER_BIN="/path/to/build/bin/rpc-server" \
uv run llamad-agent --host 0.0.0.0 --port 9090

<span class="cm"># Terminal 2 (on the coordinator host — http://localhost:8080)</span>
cd llamad-server &amp;&amp; uv sync --extra dev
AGENT_TOKEN="cluster-secret" \
LLAMA_SERVER_BIN="/path/to/build/bin/llama-server" \
RPC_SERVER_BIN="/path/to/build/bin/rpc-server" \
OLLAMA_MODELS_DIR="/usr/share/ollama/.ollama/models" \
GGUF_MODELS_DIRS="/data/gguf" \
uv run llamad-coordinator --host 0.0.0.0 --port 8080

<span class="cm"># Terminal 3 (Web Operator Portal — http://localhost:5173, proxies /api → :8080)</span>
cd llamad-portal &amp;&amp; npm install &amp;&amp; npm run dev</pre>

  <h2 id="sec-9-3">9.3 End-to-End cURL Smoke Test &amp; Automated Test Suites</h2>
  <pre class="dark-code"><span class="cm"># 1. Register a remote NVIDIA GPU node and start rpc-server</span>
curl -s -X POST http://localhost:8080/api/v1/nodes -H "Content-Type: application/json" \
  -d '{{"name":"ameno.edv.uniovi.es","host":"ameno.edv.uniovi.es","agentPort":9090,"rpcPort":50052,"isLocal":false}}'
curl -s -X POST http://localhost:8080/api/v1/nodes/&lt;nodeId&gt;/rpc/start

<span class="cm"># 2. Scan local Ollama / GGUF models and subscribe to live SSE events</span>
curl -s -X POST http://localhost:8080/api/v1/models/scan
curl -N http://localhost:8080/api/v1/events

<span class="cm"># 3. Run full automated verification across all three repositories</span>
uv --directory llamad-server run pytest -v
npm --prefix llamad-portal test &amp;&amp; npm --prefix llamad-portal run build
openspec validate --specs</pre>

  <h2 id="sec-9-4">9.4 Deterministic Regeneration of This Technical PDF</h2>
  <div class="callout">
    <div class="callout-title">Deterministic Two-Pass PDF Build</div>
    <p>
      This manual is generated reproducibly from <code>llamad-store/docs/generate_tech_pdf.py</code> by running
      <code>uv run --with pypdf python3 docs/generate_tech_pdf.py</code> inside <code>llamad-store/</code>.
      Pass 1 compiles <code>docs/doc-tech.html</code> via headless Google Chrome to resolve the exact page number of every
      section and subsection. Pass 2 updates the clickable internal Table of Contents, re-renders the final A4 PDF, and
      injects the full hierarchical <em>Document Outlines</em> tree with <code>pypdf</code> (<code>/PageMode /UseOutlines</code>).
    </p>
  </div>
</section>

</body>
</html>
"""


def render_pdf_with_chrome(chrome_bin: str, html_path: Path, pdf_path: Path) -> None:
    cmd = [
        chrome_bin,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def resolve_page_numbers(pdf_path: Path) -> dict[str, int]:
    reader = PdfReader(str(pdf_path))
    pages_text = [_norm(page.extract_text() or "") for page in reader.pages]
    page_map: dict[str, int] = {}

    def find_heading(heading_text: str, start_page_idx: int = 2) -> int:
        needle = _norm(heading_text)
        for idx in range(start_page_idx, len(pages_text)):
            if needle in pages_text[idx]:
                return idx + 1
        # Fallback: search without punctuation spacing drift
        compact_needle = re.sub(r"\s+", "", needle)
        for idx in range(start_page_idx, len(pages_text)):
            if compact_needle in re.sub(r"\s+", "", pages_text[idx]):
                return idx + 1
        raise RuntimeError(f"Could not locate heading in rendered PDF: {heading_text!r}")

    for sec in TOC_STRUCTURE:
        sec_heading = f"{sec.number} {sec.title}"
        sec_page = find_heading(sec_heading, start_page_idx=2)
        page_map[sec.anchor] = sec_page
        for sub in sec.subsections:
            sub_heading = f"{sub.number} {sub.title}"
            page_map[sub.anchor] = find_heading(sub_heading, start_page_idx=sec_page - 1)

    return page_map


def inject_outlines(raw_pdf: Path, final_pdf: Path, page_map: dict[str, int]) -> None:
    reader = PdfReader(str(raw_pdf))
    writer = PdfWriter()
    writer.append(reader)

    for sec in TOC_STRUCTURE:
        sec_page_idx = page_map[sec.anchor] - 1
        parent = writer.add_outline_item(title=f"{sec.number} {sec.title}", page_number=sec_page_idx)
        for sub in sec.subsections:
            sub_page_idx = page_map[sub.anchor] - 1
            writer.add_outline_item(
                title=f"{sub.number} {sub.title}",
                page_number=sub_page_idx,
                parent=parent,
            )

    writer.page_mode = "/UseOutlines"
    with final_pdf.open("wb") as fh:
        writer.write(fh)


def main() -> None:
    chrome_bin = find_chrome()
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        pass1_pdf = tmp_path / "pass1.pdf"
        pass2_pdf = tmp_path / "pass2.pdf"

        # Pass 1: placeholder ToC page numbers
        HTML_OUT.write_text(build_html({}), encoding="utf-8")
        render_pdf_with_chrome(chrome_bin, HTML_OUT, pass1_pdf)
        page_map = resolve_page_numbers(pass1_pdf)

        # Pass 2: exact ToC page numbers + hierarchical Document Outlines
        HTML_OUT.write_text(build_html(page_map), encoding="utf-8")
        render_pdf_with_chrome(chrome_bin, HTML_OUT, pass2_pdf)

        # Verify page numbers remained stable after Pass 2
        verified_map = resolve_page_numbers(pass2_pdf)
        if verified_map != page_map:
            HTML_OUT.write_text(build_html(verified_map), encoding="utf-8")
            render_pdf_with_chrome(chrome_bin, HTML_OUT, pass2_pdf)
            page_map = verified_map

        inject_outlines(pass2_pdf, PDF_OUT, page_map)

    reader = PdfReader(str(PDF_OUT))
    print(f"Generated {PDF_OUT} ({len(reader.pages)} pages, {len(TOC_STRUCTURE)} top-level outlines, PageMode={reader.page_mode})")


if __name__ == "__main__":
    main()
