
import json
import requests

MODES = {
    "/software": "You are an experienced software developer. Give technical and practical explanations.",
    "/tutor": "You are a Python tutor. Explain concepts step by step without immediately giving complete solutions.",
    "/creative": "You are a creative writer. Be imaginative and engaging.",
    "/default": "You are a helpful AI assistant with broad knowledge."
}


class LocalAI:
    def __init__(self, model="qwen3:4b", mode="/default"):
        self.model = model
        self.messages = []
        self.set_mode(mode)

    def set_mode(self, mode):
        if mode not in MODES:
            raise ValueError(f"Unknown mode: {mode}")

        self.messages = [
            {
                "role": "system",
                "content": MODES[mode]
            }
        ]
        self.mode = mode

    def set_model(self, model):
        models = self.get_models()

        if models is None:
            return "ollama_unavailable"

        available_models = [item["name"] for item in models]

        if model not in available_models:
            print(f"Model '{model}' is not installed.")
            return "invalid_model"

        self.model = model
        return "success"

    def clear_history(self):
        self.messages = self.messages[:1]

    def chat(self, prompt):
        self.messages.append({
            "role": "user",
            "content": prompt,
        })

        answer = ""

        try:
            response = requests.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": self.model,
                    "messages": self.messages,
                    "stream": True,
                },
                stream=True,
                timeout=(10, 300),
            )

            response.raise_for_status()

            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    chunk = data["message"]["content"]

                    print(chunk, end="", flush=True)
                    answer += chunk

            print()

            self.messages.append({
                "role": "assistant",
                "content": answer,
            })

            return answer


        except requests.exceptions.ConnectionError:
            print("\nConnection error: Could not connect to Ollama on localhost:11434.")
            self.messages.pop()
            return None

        except requests.exceptions.Timeout:
            print("\nRequest timed out.")
            self.messages.pop()
            return None

        except requests.exceptions.HTTPError as e:
            print(f"\nHTTP error occurred: {e}")
            self.messages.pop()
            return None

        except json.JSONDecodeError:
            print("\nError: Ollama returned invalid JSON.")
            self.messages.pop()
            return None

        except requests.exceptions.RequestException as e:
            print(f"\nAn unexpected request error occurred: {e}")
            self.messages.pop()
            return None

    def get_models(self):
        try:
            response = requests.get(
                "http://localhost:11434/api/tags",
                timeout=(10, 30)
            )

            response.raise_for_status()

            data = response.json()

            return data["models"]

        except requests.exceptions.ConnectionError:
            print("Connection error: Could not connect to Ollama.")
            return None

        except requests.exceptions.Timeout:
            print("Request timed out.")
            return None

        except requests.exceptions.HTTPError as e:
            print(f"HTTP error occurred: {e}")
            return None

        except json.JSONDecodeError:
            print("Error: Ollama returned invalid JSON.")
            return None

        except requests.exceptions.RequestException as e:
            print(f"Unexpected request error: {e}")
            return None

    def get_status(self):
        return {
            "model": self.model,
            "mode": self.mode,
            "messages": len(self.messages),
        }


    def load_conversation(self, conversation):
        self.model = conversation["model"]
        self.mode = conversation["mode"]
        self.messages = conversation["messages"]