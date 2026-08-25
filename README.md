# 🔱Cerberus AI Gateway(Pro)

Cerberus is a high-performance, open-source AI Gateway and Optimizer designed to be the ultimate edge proxy for startups scaling LLM applications. 

By sitting between your application and the LLMs (OpenAI, Gemini, local vLLM, etc.), Cerberus applies advanced caching, dynamic routing, cybersecurity, and background speculation to **slash latency to sub-millisecond levels** and **reduce inference costs by up to 80%**.

## 🚀 Quick Start (CLI)

Cerberus is designed to be developer-friendly. You can install it as a command-line tool.
---

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/your-org/cerberus.git
cd cerberus

# Install as a CLI tool
pip install -e .
```

### 2. Initialization & Run

```bash
# Initialize configuration (creates .env)
cerberus init

# Start the gateway
cerberus start

# Run the test suite
cerberus test
```

Open **http://localhost:8000** to view the live Premium Dashboard!

## 🛡️ Enterprise AI Cybersecurity

Cerberus acts as a protective shield for your application:
- **Prompt Injection Defense**: Blocks adversarial jailbreaks automatically.
- **PII Data Masking**: Automatically strips out PII (Emails, SSNs, Credit Cards) via the `PIIMasker` *before* the prompt is sent to external LLMs.
- **Data Leakage Prevention**: The `OutputScanner` scans LLM responses for internal secrets (AWS Keys, Passwords) and blocks them from reaching the user.
- **HIPAA/GDPR Compliance Modes**: Specialized vaults to map PHI securely and right-to-be-forgotten endpoints.

## 🦜🔗 Native LangChain Integration

Cerberus natively integrates with LangChain, allowing you to intercept and optimize your existing RAG pipelines without rewriting code.

```python
from app.integrations.langchain import ChatCerberus, CerberusSecurityCallbackHandler
from langchain_core.messages import HumanMessage

# Drop-in replacement for ChatOpenAI / ChatVertexAI
chat = ChatCerberus(api_key="cerberus-demo-key", model_name="gemini-2.5-pro")

# Attach the Security Callback to block PII and Prompt Injections in LangChain!
security_guard = CerberusSecurityCallbackHandler(block_on_injection=True)

response = chat.invoke(
    [HumanMessage(content="Explain Kubernetes in two sentences.")],
    config={"callbacks": [security_guard]}
)
print(response.content)
```

## 💡 Standard OpenAI-Compatible API

If you aren't using LangChain, Cerberus perfectly mirrors the OpenAI API.

```python
import openai

client = openai.Client(
    base_url="http://localhost:8000/v1",
    api_key="cerberus-demo-key"
)

response = client.chat.completions.create(
    model="gemini-2.5-pro",
    messages=[{"role": "user", "content": "Hello Cerberus!"}]
)
print(response.choices[0].message.content)
```

## 📚 Documentation

Explore the complete documentation in the [`docs/`](docs/README.md) hub:

- [Architecture & 14-Stage Pipeline](docs/technical/ARCHITECTURE.md) - The zero-trust pipeline, SIMD vector caching, and failover design.
- [Enterprise Features](docs/technical/FEATURES.md) - Deep dive into all 12 enterprise features (MoA, Speculation, Honeypot).
- [API Reference](docs/technical/API_REFERENCE.md) - Complete API documentation.
- [Full Documentation Index](docs/README.md) - Technical, Business GTM, and Product design docs.

