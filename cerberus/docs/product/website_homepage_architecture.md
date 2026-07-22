# Cerberus: Website Homepage Architecture & Copy

**Target Audience:** CTOs, VP of Engineering, Lead AI Developers at Startups and Enterprises.
**Tone:** Authoritative, Developer-Centric, Premium, Secure.

---

## 1. Hero Section (Above the Fold)
*The goal here is immediate clarity and impact. They need to know what it is and why they care in 3 seconds.*

- **Eyebrow Text (Small, above headline):** THE OPEN-SOURCE AI INFRASTRUCTURE
- **Headline (H1):** The Ultimate Edge Proxy for Scaling LLM Applications.
- **Sub-headline (H2):** Slash API latency to sub-milliseconds, cut OpenAI bills by 80%, and enforce enterprise-grade security—without changing a single line of your application logic.
- **Primary CTA Button:** `Get Started - Open Source`
- **Secondary CTA Button:** `Book Enterprise Demo`
- **Visual:** A sleek, dark-mode animated graphic showing a slow request hitting Cerberus, hitting the `TurboVec` semantic cache, and returning instantly, while blocking a red "Prompt Injection" attack.

## 2. Social Proof / Trust Bar
*Immediately establish credibility.*

- **Text:** Powering secure, high-throughput AI at scale.
- **Logos:** (Placeholders for early adopters / open-source traction) "Backed by developers from..." [Logo 1] [Logo 2] [Logo 3]

## 3. The Problem Section
*Agitate the pain points they are feeling right now.*

- **Headline:** Scaling GenAI is broken. We fixed it.
- **Columns (3):**
  - **💸 The Cost Crisis:** "You're paying for the exact same LLM generations millions of times."
  - **🐢 The Latency Bottleneck:** "Users bounce when chatbots take 5 seconds to type."
  - **🚨 The Security Nightmare:** "Sending raw PII to 3rd-party LLMs violates HIPAA and GDPR."

## 4. The Solution / Developer Experience
*Show, don't tell. Developers want to see code.*

- **Headline:** Drop-in integration in under 60 seconds.
- **Copy:** Cerberus is fully API-compatible with OpenAI. Just change your `base_url`. We handle the rest.
- **Code Snippet Block (Dark Theme):**
```python
import openai

client = openai.Client(
-   base_url="https://api.openai.com/v1",
+   base_url="https://api.your-cerberus-gateway.com/v1",
    api_key="your-cerberus-key"
)

# You just got Semantic Caching, PII Masking, and Compute Arbitrage.
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello World!"}]
)
```

## 5. Core Features (Bento Box Layout)
*Use a modern UI "Bento Box" grid to highlight features visually.*

- **Box 1: Zero-Latency Semantic Caching (TurboVec)**
  - *Copy:* Our embedded, SIMD-optimized vector cache understands intent. Ask the same question differently, get the cached answer in < 1ms. No external databases required.
- **Box 2: The Security Vault (HIPAA/SOC2)**
  - *Copy:* Zero-trust architecture. Cerberus automatically masks PII, SSNs, and Credit Cards before they hit the LLM, mapping them back locally on the return trip.
- **Box 3: Token Wall Street (Compute Arbitrage)**
  - *Copy:* If OpenAI spikes to 2000ms latency, Cerberus automatically routes the request to Gemini-Flash or your local vLLM to guarantee strict SLAs.
- **Box 4: Native LangChain Hooks**
  - *Copy:* Plug our `ChatCerberus` and Security Callbacks directly into your existing RAG pipelines.

## 6. Use Cases
*Who uses this and why?*

- **Healthcare & FinTech:** "Achieve instant compliance. Let your AI interact with patients and financial data without leaking PHI/PII to external vendors."
- **High-Traffic Consumer Apps:** "Survive viral spikes. Our Request Coalescer deduplicates massive concurrent traffic, saving you thousands of dollars a minute."

## 7. Final Call to Action
- **Headline:** Stop paying for redundant tokens.
- **Copy:** Join thousands of developers building scalable, secure AI infrastructure.
- **CTA:** `pip install cerberus-gateway`
- **Link:** `Read the Documentation ➔`

## 8. Footer
- Links to GitHub, Discord Community, Docs, Enterprise Pricing, Privacy Policy.
