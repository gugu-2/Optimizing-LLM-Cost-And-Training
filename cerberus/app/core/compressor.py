"""
Prompt Compressor (Advanced Compression Engine)
===============================================
Intercepts massive prompts and uses data-type-specific heuristics
to compress the text by up to 95% (inspired by Headroom, RTK, and CCE).
"""
import re
import json
import logging

logger = logging.getLogger("cerberus.compressor")

STOP_WORDS = {
    "a", "an", "the", "this", "that", "these", "those",
    "is", "am", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did",
    "to", "of", "in", "for", "on", "with", "as", "by", "at", "from",
    "i", "you", "he", "she", "it", "we", "they",
    "me", "him", "her", "us", "them",
    "my", "your", "his", "their",
    "very", "really", "quite", "just", "please", "kindly",
    "can", "could", "would", "should",
    "here", "there", "now", "then"
}

class PromptCompressor:
    """Advanced middleware compression pipeline."""
    
    def __init__(self, target_ratio: float = 0.8):
        self.target_ratio = target_ratio
        
    def _minify_json(self, text: str) -> str:
        """Minifies JSON by stripping whitespace and removing nulls."""
        try:
            # Simple heuristic: try to parse the entire text as JSON
            obj = json.loads(text)
            
            # Recursive function to remove nulls
            def clean_nulls(d):
                if isinstance(d, dict):
                    return {k: clean_nulls(v) for k, v in d.items() if v is not None}
                elif isinstance(d, list):
                    return [clean_nulls(v) for v in d if v is not None]
                return d
                
            cleaned = clean_nulls(obj)
            return json.dumps(cleaned, separators=(',', ':'))
        except json.JSONDecodeError:
            return text

    def _compress_logs(self, text: str) -> str:
        """Strips timestamps, progress bars, and duplicate lines from logs (RTK style)."""
        lines = text.split('\n')
        compressed_lines = []
        seen_lines = set()
        
        # Regex for common timestamps (e.g. 2026-07-18 10:15:30 or [10:15:30])
        timestamp_pattern = re.compile(r'^(\[?\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}[,.]?\d*Z?\]?|\[?\d{2}:\d{2}:\d{2}\]?)\s*')
        # Regex for progress bars (e.g. [=====>   ] 60%)
        progress_pattern = re.compile(r'\[=+\s*>?\s*\]\s*\d+%?')
        
        for line in lines:
            # Strip timestamps
            clean_line = timestamp_pattern.sub('', line)
            # Skip progress bars
            if progress_pattern.search(clean_line):
                continue
                
            clean_line = clean_line.strip()
            if not clean_line:
                continue
                
            # Deduplicate exact repeating log lines
            if clean_line not in seen_lines:
                compressed_lines.append(clean_line)
                seen_lines.add(clean_line)
                
        return '\n'.join(compressed_lines)

    def _compress_code(self, text: str) -> str:
        """Heuristically strips comments and empty lines from code (CCE style)."""
        # Remove single line comments (Python/JS/Rust/C)
        text = re.sub(r'^\s*(#|//).*$', '', text, flags=re.MULTILINE)
        # Remove empty lines
        text = re.sub(r'\n\s*\n', '\n', text)
        return text

    def _compress_natural_language(self, text: str) -> str:
        """Removes stop words and redundant punctuation."""
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"([!?,.;])\1+", r"\1", text)
        
        words = text.split()
        if len(words) > 10:
            filtered_words = []
            for word in words:
                clean_word = re.sub(r"[^\w\s]", "", word).lower()
                if clean_word not in STOP_WORDS:
                    filtered_words.append(word)
            text = " ".join(filtered_words)
            
        return text.strip()

    async def compress(self, prompt: str) -> str:
        """Runs the prompt through the appropriate compression pipeline."""
        original_length = len(prompt.split())
        
        # Determine data type heuristically
        if prompt.strip().startswith('{') and prompt.strip().endswith('}'):
            logger.info("[COMPRESSOR] Detected JSON payload. Running JSON Minifier...")
            compressed_text = self._minify_json(prompt)
        elif "INFO" in prompt or "ERROR" in prompt or re.search(r'\d{2}:\d{2}:\d{2}', prompt):
            logger.info("[COMPRESSOR] Detected Server Logs. Running Log Token Killer...")
            compressed_text = self._compress_logs(prompt)
        elif ("def " in prompt or "class " in prompt or "function(" in prompt or "fn " in prompt) and "{" in prompt:
            logger.info("[COMPRESSOR] Detected Source Code. Running AST Stripper...")
            compressed_text = self._compress_code(prompt)
        else:
            compressed_text = self._compress_natural_language(prompt)
            
        # Fallback to ensure we don't return empty string if compression was too aggressive
        if not compressed_text.strip():
            compressed_text = prompt
            
        compressed_length = len(compressed_text.split())
        
        if original_length > 0:
            ratio = compressed_length / original_length
            logger.info(
                f"[COMPRESSOR] Shrunk prompt from {original_length} to {compressed_length} words "
                f"(Ratio: {ratio:.2f}x). Saved {(1 - ratio)*100:.0f}% tokens!"
            )
            
        return compressed_text

compressor = PromptCompressor()
