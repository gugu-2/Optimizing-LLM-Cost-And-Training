import logging
import asyncio

logger = logging.getLogger("cerberus.intent_classifier")

_classifier = None

def get_classifier():
    global _classifier
    if _classifier is None:
        try:
            from transformers import pipeline
            # Use a small zero-shot classifier
            _classifier = pipeline("zero-shot-classification", model="typeform/distilbert-base-uncased-mnli")
            logger.info("Local BERT Intent Classifier loaded.")
        except ImportError:
            logger.warning("Transformers not installed. Intent classifier will run in dummy mode.")
            _classifier = "dummy"
        except Exception as e:
            logger.warning(f"Error loading Transformers. Running in dummy mode: {e}")
            _classifier = "dummy"
    return _classifier

async def classify_intent(prompt: str) -> str:
    # Offload to a thread so it doesn't block the async loop
    return await asyncio.to_thread(_sync_classify, prompt)

def _sync_classify(prompt: str) -> str:
    clf = get_classifier()
    if clf == "dummy":
        # Fallback dummy logic
        p_lower = prompt.lower()
        if "write a" in p_lower or "code" in p_lower or "def " in p_lower or "function" in p_lower:
            return "code_gen"
        elif "summarize" in p_lower or "tl;dr" in p_lower:
            return "summarization"
        return "casual_chat"

    labels = ["casual_chat", "code_gen", "summarization", "question_answering"]
    try:
        # Get predictions
        res = clf(prompt, labels)
        top_label = res["labels"][0]
        logger.info(f"BERT Classified prompt as: {top_label}")
        return top_label
    except Exception as e:
        logger.error(f"Error classifying intent: {e}")
        return "casual_chat"
