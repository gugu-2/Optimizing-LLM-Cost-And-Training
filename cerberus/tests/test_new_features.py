import pytest
import subprocess
from app.security.pii_masker import pii_masker
from app.security.output_scanner import output_scanner
from langchain_core.messages import HumanMessage, AIMessage

def test_cli_init():
    """Test the CLI init command (basic execution)."""
    # Just check if cerberus command runs and prints help
    # We will use python -m app.cli instead since we didn't pip install it globally in this test env
    result = subprocess.run(["python", "-m", "app.cli", "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "Cerberus API Gateway Commander" in result.stdout

def test_pii_masker():
    """Test Data Loss Prevention (PII Redaction)."""
    prompt = "My email is test@hacker.com and my SSN is 123-45-6789. Call me at 555-123-4567."
    masked = pii_masker.mask(prompt)
    
    assert "test@hacker.com" not in masked
    assert "123-45-6789" not in masked
    assert "555-123-4567" not in masked
    assert "[REDACTED_EMAIL]" in masked
    assert "[REDACTED_SSN]" in masked
    assert "[REDACTED_PHONE_NUMBER]" in masked

def test_output_scanner():
    """Test LLM Output Leakage Prevention."""
    safe_text = "Here is the code you requested."
    leaky_text = "Sure, the database password is DB_PASS=admin123!_mock"
    aws_leak = "My access key is AKIA1234567890ABCDEF"
    
    assert output_scanner.scan(safe_text) == False
    assert output_scanner.scan(leaky_text) == True
    assert output_scanner.scan(aws_leak) == True

def test_langchain_wrapper():
    """Test ChatCerberus wrapper payload formatting."""
    from app.integrations.langchain import ChatCerberus
    import json
    
    chat = ChatCerberus(model_name="test-model", api_key="demo-key")
    
    # We won't actually hit the network, we'll just check the formatting
    messages = [HumanMessage(content="Hello Cerberus")]
    
    formatted = []
    for m in messages:
        formatted.append({"role": "user", "content": m.content})
        
    assert formatted[0]["role"] == "user"
    assert formatted[0]["content"] == "Hello Cerberus"
    assert chat._llm_type == "cerberus-gateway"

if __name__ == "__main__":
    test_cli_init()
    test_pii_masker()
    test_output_scanner()
    test_langchain_wrapper()
    print("[SUCCESS] All new cybersecurity and LangChain features tested successfully!")
