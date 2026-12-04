from pathlib import Path
import uuid
from datetime import datetime
import json


class ConversationManager:
    def __init__(self):
        self.data_dir = Path('data/conversations')
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def create_conversation(self, model, mode):
        conversation_id = str(uuid.uuid4())

        conversation = {
            "id": conversation_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "model": model,
            "mode": mode,
            "messages": []
        }

        return conversation

    def save_conversation(self, conversation):
        file_path = self.data_dir / f"{conversation['id']}.json"

        conversation["updated_at"] = datetime.now().isoformat()

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(conversation, file, indent=4, ensure_ascii=False)


    def load_conversation(self, conversation_id):
        file_path = self.data_dir / f"{conversation_id}.json"

        if not file_path.exists():
            return None

        with open(file_path, "r", encoding="utf-8") as file:
            conversation = json.load(file)

        return conversation

    def list_conversations(self):
        conversations = []

        for file_path in self.data_dir.glob("*.json"):
            with open(file_path, "r", encoding="utf-8") as file:
                conversation = json.load(file)
                conversations.append(conversation)

        return conversations

    def delete_conversation(self, conversation_id):
        file_path = self.data_dir / f"{conversation_id}.json"

        if not file_path.exists():
            return False

        file_path.unlink()

        return True