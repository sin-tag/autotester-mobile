# AutoTester Mobile

**LLM-powered autonomous mobile app testing platform**

[English](#overview) | [Tiếng Việt](#tổng-quan)

---

## Overview

AutoTester Mobile is an intelligent mobile application testing platform that uses Large Language Models (LLMs) to autonomously execute test cases on Android devices. Inspired by [MobileAgent](https://github.com/X-PLUG/MobileAgent), it combines vision-based UI understanding with multi-agent collaboration to perceive, plan, execute, and verify test scenarios — without requiring any app-specific code or backend access.

### Key Features

- **Multi-Agent Testing Engine** — Planner, Executor, Reflector, Notetaker, and Verifier agents work together to execute and validate test cases
- **Multi-Provider LLM Support** — Seamlessly switch between OpenAI, Google Gemini, Azure OpenAI, AWS Bedrock, Ollama (local), and OpenRouter via a unified LiteLLM interface
- **Smart Test Case Linking** — Define dependencies (`depends_on`, `blocks`, `prerequisite_for`, `related`) between test cases with automatic execution ordering via topological sort
- **Vision-Aware Model Selection** — UI tests automatically route to vision/multimodal models; functional tests can use cheaper text-only models
- **CI/CD Integration** — Accept APK files via upload or URL, auto-install on devices, and trigger test suites from GitHub Actions, GitLab CI, Jenkins, or any webhook-capable CI system
- **Real-Time Execution Streaming** — Watch live screenshots, agent decisions, and test progress via WebSocket
- **Cost Analytics** — Track LLM spending per provider, model, test run, and vision vs. text breakdown
- **Web Dashboard** — Full-featured Next.js UI for managing test cases, devices, providers, and results

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Web Dashboard (Next.js)               │
│  Test Cases │ Test Runs │ Devices │ LLM Config │ CI/CD  │
└──────────────────────────┬──────────────────────────────┘
                           │ REST API + WebSocket
┌──────────────────────────┴──────────────────────────────┐
│                   FastAPI Backend                         │
│                                                          │
│  ┌─────────────────────────────────────────────────┐    │
│  │              Agent Engine                        │    │
│  │  Planner → Executor → Reflector → Verifier      │    │
│  └──────────┬──────────────────────┬───────────────┘    │
│             │                      │                     │
│  ┌──────────┴─────────┐  ┌───────┴──────────────┐     │
│  │   Device Control    │  │   LLM Provider Layer  │     │
│  │   (ADB Controller)  │  │   (LiteLLM Unified)   │     │
│  └──────────┬─────────┘  └───────┬──────────────┘     │
│             │                      │                     │
└─────────────┼──────────────────────┼─────────────────────┘
              │                      │
     ┌────────┴────────┐    ┌───────┴───────────────────┐
     │ Android Device  │    │ OpenAI │ Gemini │ Azure   │
     │ (ADB over USB)  │    │ Bedrock │ Ollama │ Router │
     └─────────────────┘    └───────────────────────────┘
```

### How It Works

1. **Define Test Cases** — Write test steps in natural language with expected results
2. **Configure LLM Provider** — Choose your preferred AI provider and models
3. **Connect Device** — Plug in an Android device or start an emulator
4. **Execute** — The agent engine takes screenshots, reasons about the UI, performs actions, and verifies results
5. **Review** — See detailed results with screenshots, agent reasoning, and cost breakdown

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- MongoDB 7.0+
- Android SDK (ADB) installed and in PATH
- An Android device with USB debugging enabled, or Android emulator

### Setup

```bash
# Clone the repository
git clone https://github.com/sin-tag/autotester-mobile.git
cd autotester-mobile

# Start MongoDB
docker compose up -d mongodb

# Backend setup
cd backend
pip install -e .
cp ../.env.example .env
# Edit .env with your LLM API keys
uvicorn app.main:app --reload --port 8000

# Frontend setup (new terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 to access the dashboard.

### First Test Run

1. Go to **LLM Config** → Add your OpenAI API key (or any supported provider)
2. Go to **Devices** → Verify your Android device is detected
3. Go to **Test Cases** → Create a test case:
   - Title: "Open Settings and check About"
   - App Package: `com.android.settings`
   - Step 1: "Open the Settings app" → Expected: "Settings main screen is visible"
   - Step 2: "Scroll down and tap About phone" → Expected: "About phone screen shows device info"
4. Go to **Test Runs** → Select your test case and device → Start Run
5. Watch the live execution with real-time screenshots

---

## Tổng Quan

AutoTester Mobile là nền tảng kiểm thử ứng dụng di động thông minh sử dụng Large Language Models (LLMs) để tự động thực thi test cases trên thiết bị Android. Lấy cảm hứng từ [MobileAgent](https://github.com/X-PLUG/MobileAgent), kết hợp nhận dạng UI bằng thị giác với hệ thống đa agent để nhận diện, lập kế hoạch, thực thi và xác minh các kịch bản kiểm thử.

### Tính Năng Chính

- **Hệ thống đa Agent** — Planner, Executor, Reflector, Notetaker và Verifier phối hợp thực thi và xác minh test cases
- **Hỗ trợ nhiều LLM Provider** — Chuyển đổi linh hoạt giữa OpenAI, Google Gemini, Azure, AWS Bedrock, Ollama (local) và OpenRouter
- **Liên kết Test Cases thông minh** — Định nghĩa dependencies giữa các test cases với tự động sắp xếp thứ tự thực thi
- **Tự động chọn Model** — Test UI dùng vision model, test chức năng dùng text model tiết kiệm chi phí
- **Tích hợp CI/CD** — Nhận file APK qua upload hoặc URL, tự động cài đặt và chạy test khi deploy
- **Streaming real-time** — Xem trực tiếp screenshot, quyết định của agent và tiến trình test qua WebSocket
- **Phân tích chi phí** — Theo dõi chi phí LLM theo provider, model, test run
- **Dashboard web** — Giao diện Next.js đầy đủ để quản lý test cases, thiết bị, providers và kết quả

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python 3.11+, FastAPI, Motor (async MongoDB) |
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS, shadcn/ui |
| Database | MongoDB 7.0+ |
| LLM Layer | LiteLLM (unified multi-provider interface) |
| Device Control | ADB (Android Debug Bridge) |
| Real-time | WebSocket |
| State Management | Zustand + TanStack Query |
| Charts | Recharts |

## Supported LLM Providers

| Provider | Text Models | Vision Models | Notes |
|----------|-------------|---------------|-------|
| OpenAI | GPT-4o-mini, GPT-4-turbo | GPT-4o | Recommended default |
| Google | Gemini 1.5 Flash | Gemini 1.5 Pro | Cost-effective |
| Azure OpenAI | GPT-4o (deployment) | GPT-4o (deployment) | Enterprise |
| AWS Bedrock | Claude 3.5 Sonnet | Claude 3.5 Sonnet | IAM auth |
| Ollama | Llama 3, Mistral | LLaVA, Moondream | Free, local |
| OpenRouter | 500+ models | Model-dependent | Unified gateway |

## License

This project is licensed under the [Business Source License 1.1](LICENSE) — see the LICENSE file for details.

**TL;DR:** You can use, modify, and run AutoTester Mobile freely for internal purposes. The only restriction is offering it as a hosted/managed service to third parties without a commercial license. The code automatically converts to Apache License 2.0 on the Change Date.

## Acknowledgements

- [MobileAgent](https://github.com/X-PLUG/MobileAgent) by X-PLUG (Alibaba) — architecture inspiration
- [LiteLLM](https://github.com/BerriAI/litellm) — multi-provider LLM abstraction
- [shadcn/ui](https://ui.shadcn.com/) — UI component library
