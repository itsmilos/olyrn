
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
        if not isinstance(model, str) or not model.strip():
            raise ValueError("Invalid model name.")

        self.model = model
        self.messages = []
        self.set_mode(mode)

    def set_mode(self, mode):
        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError(f"Unknown mode: {mode}")

        self.messages = [
            {
                "role": "system",
                "content": MODES[mode]
            }
        ]

        self.mode = mode

    def set_model(self, model):
        if not isinstance(model, str) or not model.strip():
            return "invalid_model"

        models = self.get_models()

        if models is None:
            return "ollama_unavailable"

        if not isinstance(models, list):
            return "ollama_unavailable"

        available_models = []

        for item in models:
            if not isinstance(item, dict):
                return "ollama_unavailable"

            name = item.get("name")

            if not isinstance(name, str) or not name.strip():
                return "ollama_unavailable"

            available_models.append(name)

        if model not in available_models:
            print(f"Model '{model}' is not installed.")
            return "invalid_model"

        self.model = model
        return "success"

    def clear_history(self):
        self.messages = self.messages[:1]

    def chat(self, prompt):
        if not isinstance(prompt, str) or not prompt.strip():
            return None

        self.messages.append({
            "role": "user",
            "content": prompt,
        })

        answer = ""
        response = None
        completed = False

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
                if not line:
                    continue

                data = json.loads(line)

                if not isinstance(data, dict):
                    raise ValueError("Invalid Ollama response structure.")

                if "error" in data:
                    raise ValueError(str(data["error"]))

                if "message" in data:
                    message = data["message"]

                    if not isinstance(message, dict):
                        raise ValueError("Invalid message structure.")

                    chunk = message.get("content")

                    if not isinstance(chunk, str):
                        raise ValueError("Invalid message content.")

                    print(chunk, end="", flush=True)
                    answer += chunk

                elif data.get("done") is not True:
                    raise ValueError("Missing message in Ollama response.")

                if data.get("done") is True:
                    completed = True
                    break

            if not completed:
                raise ValueError("Ollama stream ended unexpectedly.")

            print()

            self.messages.append({
                "role": "assistant",
                "content": answer,
            })

            return answer

        except requests.exceptions.ConnectionError:
            print("\nConnection error: Could not connect to Ollama.")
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

        except requests.exceptions.RequestException as e:
            print(f"\nRequest error occurred: {e}")
            self.messages.pop()
            return None

        except (json.JSONDecodeError, ValueError, TypeError) as e:
            print(f"\nInvalid Ollama response: {e}")
            self.messages.pop()
            return None

        finally:
            if response is not None:
                try:
                    response.close()
                except requests.exceptions.RequestException:
                    pass

    def get_models(self):
        response = None

        try:
            response = requests.get(
                "http://localhost:11434/api/tags",
                timeout=(10, 30)
            )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("Invalid Ollama response structure.")

            models = data.get("models")

            if not isinstance(models, list):
                raise ValueError("Invalid models list.")

            for model in models:
                if not isinstance(model, dict):
                    raise ValueError("Invalid model entry.")

                name = model.get("name")

                if not isinstance(name, str) or not name.strip():
                    raise ValueError("Invalid model name.")

            return models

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

        except (ValueError, TypeError) as e:
            print(f"Invalid Ollama response: {e}")
            return None

        finally:
            if response is not None:
                try:
                    response.close()
                except requests.exceptions.RequestException:
                    pass

    def get_status(self):
        return {
            "model": self.model,
            "mode": self.mode,
            "messages": len(self.messages),
        }

    def load_conversation(self, conversation):
        if not isinstance(conversation, dict):
            raise ValueError("Invalid conversation structure.")

        model = conversation.get("model")
        mode = conversation.get("mode")
        messages = conversation.get("messages")

        if not isinstance(model, str) or not model.strip():
            raise ValueError("Invalid conversation model.")

        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError(f"Unknown mode: {mode}")

        if not isinstance(messages, list) or not messages:
            raise ValueError("Invalid conversation messages.")

        for index, message in enumerate(messages):
            if not isinstance(message, dict):
                raise ValueError("Invalid message structure.")

            role = message.get("role")
            content = message.get("content")

            if not isinstance(content, str):
                raise ValueError("Invalid message content.")

            if index == 0:
                if role != "system":
                    raise ValueError(
                        "Conversation must start with a system message."
                    )

                if content != MODES[mode]:
                    raise ValueError(
                        "System message does not match conversation mode."
                    )

            elif role not in ("user", "assistant"):
                raise ValueError("Invalid message role.")

            if index > 0 and messages[index - 1]["role"] == role:
                raise ValueError(
                    "Conversation messages must alternate between user and assistant."
                )

        self.model = model
        self.mode = mode
        self.messages = [message.copy() for message in messages]
