import argparse
import os
import re
import subprocess
import tempfile

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat.chat_completion import ChatCompletion
from pathlib import Path


load_dotenv()


SYSTEM_PROMPT = """
    Ты генератор Mermaid-диаграмм.
    Отвечай в соответствии с правилами:
    1. Возвращай только Mermaid-код без ```, никаких пояснений до и после.
    2. Mermaid-код должен быть валидным и соответствовать запросу.
    3. Если не указан тип диаграммы, выбери наиболее подходящий самостоятельно.
"""


def get_prompt(input_path: str) -> str | None:
    """Get prompt text from spicified input file"""
    try:
        prompt = Path(input_path).read_text(encoding="utf-8")
    except IOError:
        print(f"Error: file {input_path} not found")
        return None
    if len(prompt) == 0:
        print(f"Error: file {input_path} is empty")
        return None
    return prompt


def get_model_response(prompt: str) -> str | None:
    """Get model response to prompt"""
    api_key = os.environ.get("API_KEY")
    base_url = os.environ.get("BASE_URL")

    if api_key is None or base_url is None:
        print("Error: API_KEY and BASE_URL env variables must be set (fill .env)")
        return None

    client: OpenAI = OpenAI(
        api_key=api_key,
        base_url=base_url,
    )

    print("Requesting diagram from model...")
    completion: ChatCompletion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
    )

    if len(completion.choices) == 0 or completion.choices[0].message.content is None:
        print("Error: model response is empty")
        return None

    return completion.choices[0].message.content


def normalize_response(response: str) -> str:
    """Extract Mermaid code from model response"""
    response = response.strip()
    match = re.search(
        pattern=r"```(?:\s*mermaid)?\s*(.*?)```",
        string=response,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if match:
        return match.group(1).strip()
    return response


def mermaid_to_diagram(output_path: str, mermaid: str) -> bool:
    """Convert mermaid diagram code to PNG and save to file"""
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    def save_mermaid_on_error(error: str) -> None:
        mermaid_path = output.with_suffix(".mmd")
        mermaid_path.write_text(mermaid, encoding="utf-8")
        print(
            f"Error: {error}. Mermaid code saved to file {mermaid_path}",
        )

    print("Generating PNG file from Mermaid code...")
    with tempfile.TemporaryDirectory() as td:
        tmp_mermaid_file = Path(td) / "diagram.mmd"
        tmp_mermaid_file.write_text(mermaid, encoding="utf-8")

        cmd = ["mmdc", "-i", str(tmp_mermaid_file), "-o", str(output)]

        try:
            sub_proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            save_mermaid_on_error("PNG generation timed out")
            return False
        if sub_proc.returncode != 0:
            save_mermaid_on_error("failed to convert Mermaid code to PNG diagram")
            print("Output:")
            if sub_proc.stdout:
                print(sub_proc.stdout)
            if sub_proc.stderr:
                print(sub_proc.stderr)
            return False
    print(f"Diagram sucessfully saved to {output}")
    return True


def get_diagram(input_path: str, output_path: str) -> None:
    """Send task to LLM and create a PNG diagram"""
    prompt: str | None = get_prompt(input_path=input_path)
    if prompt is None:
        print("Task not found. Aborting")
        return

    model_response: str | None = get_model_response(prompt=prompt)
    if model_response is None:
        print("Failed to get model response. Aborting")
        return

    normalized_response: str = normalize_response(model_response)
    result: bool = mermaid_to_diagram(
        output_path=output_path,
        mermaid=normalized_response,
    )
    if not result:
        print("Failed to create PNG file. Aborting")
        return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="")
    parser.add_argument("input", help="Path to input text file with task description")
    parser.add_argument(
        "--output",
        help="Path to output PNG file",
        default="./diagram.png",
    )

    args = parser.parse_args()
    get_diagram(args.input, args.output)
