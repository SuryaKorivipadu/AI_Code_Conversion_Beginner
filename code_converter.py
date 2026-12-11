r"""
This code converts powershell to python.

Input:
Powershell code present at data\EndpointReadinessAuditing.ps1

Logic:
1. Read the powershell code from the file.
2. Chunk the code using python tree-sitter tree-sitter-powershell modules.
3. Convert the powershell code to python using based on below sample SLM calling code:
import ollama, time
start_time = time.time()
response =  ollama.chat(model='qwen2.5vl:3b', messages=[ { 'role': 'user', 'content': 'Describe this image in detail.', 'images': [r"C:\Users\Surya\OneDrive\data\read\pdf_images\2_EMR7.pdf\EMR7.pdf-0001-10.png"]}])
print(response['message']['content'])
end_time = time.time()
print(f"Execution time: {end_time - start_time} seconds")
4. Save output python to data\EndpointReadinessAuditing.py

Packages required:
pip install tree-sitter tree-sitter-powershell ollama
"""

from pathlib import Path
import time

import ollama
from tree_sitter import Language, Parser


BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "data" / "EndpointReadinessAuditing.ps1"
OUTPUT_FILE = BASE_DIR / "data" / "EndpointReadinessAuditing.py"
MODEL = "qwen2.5vl:3b"


def load_powershell_language() -> Language:
    """Load the Tree-sitter PowerShell language grammar."""
    try:
        import tree_sitter_powershell

        language = getattr(tree_sitter_powershell, "language", None)
        if callable(language):
            return Language(language())
        return Language(language)
    except (ImportError, AttributeError, TypeError) as exc:
        raise RuntimeError(
            "Install the required packages with: "
            "pip install tree-sitter tree-sitter-powershell ollama"
        ) from exc


def chunk_source(source: str, max_chunk_chars: int = 6000) -> list[str]:
    """Split PowerShell source into syntax-aware top-level chunks."""
    parser = Parser(load_powershell_language())
    source_bytes = source.encode("utf-8")
    tree = parser.parse(source_bytes)

    chunks = []
    for child in tree.root_node.children:
        chunk = source_bytes[child.start_byte:child.end_byte].decode("utf-8")
        if chunk.strip():
            chunks.append(chunk)

    if not chunks:
        chunks = [source]

    bounded_chunks = []
    for chunk in chunks:
        if len(chunk) <= max_chunk_chars:
            bounded_chunks.append(chunk)
        else:
            bounded_chunks.extend(
                chunk[index:index + max_chunk_chars]
                for index in range(0, len(chunk), max_chunk_chars)
            )

    return bounded_chunks


def convert_chunk(chunk: str, chunk_number: int, chunk_count: int) -> str:
    prompt = (
        "Convert the following PowerShell code to idiomatic Python. "
        "Preserve behavior, comments, functions, variables, error handling, and "
        "Windows/PowerShell semantics where practical. Output only the Python code, "
        "with no Markdown fences or explanations.\n\n"
        f"PowerShell chunk {chunk_number} of {chunk_count}:\n"
        f"```powershell\n{chunk}\n```"
    )

    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return response["message"]["content"].strip()


def main() -> None:
    if not INPUT_FILE.is_file():
        raise FileNotFoundError(f"PowerShell input file not found: {INPUT_FILE}")

    source = INPUT_FILE.read_text(encoding="utf-8-sig")
    chunks = chunk_source(source)

    converted_chunks = []
    start_time = time.time()

    for index, chunk in enumerate(chunks, start=1):
        print(f"Converting chunk {index}/{len(chunks)}...")
        converted_chunks.append(convert_chunk(chunk, index, len(chunks)))

    converted = "\n\n".join(converted_chunks).strip()
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(converted + "\n", encoding="utf-8")

    elapsed = time.time() - start_time
    print(f"Saved Python code to {OUTPUT_FILE}")
    print(f"Execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()


