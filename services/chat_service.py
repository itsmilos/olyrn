from ai import LocalAI
from conversation_manager import ConversationManager

class ChatService:
    def __init__(self):
        self.manager = ConversationManager()

    def create_conversation(self):
        ai = LocalAI()
        conversation = self.manager.create_conversation(
            ai.model,
            ai.mode,
        )

        self.manager.save_conversation(conversation)

        return conversation

    def load_conversation(self, conversation_id):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return False

        return True

    def send_message(self, conversation_id, prompt):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return "not_found"

        ai = LocalAI()
        ai.load_conversation(conversation)

        answer = ai.chat(prompt)

        if answer is None:
            return "ollama_unavailable"

        conversation["messages"] = ai.messages

        self.manager.save_conversation(conversation)

        return answer


    def set_mode(self, conversation_id, mode):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return False

        ai = LocalAI()
        ai.load_conversation(conversation)

        ai.set_mode(mode)

        conversation["mode"] = ai.mode
        conversation["messages"] = ai.messages

        self.manager.save_conversation(conversation)

        return True


    def set_model(self, conversation_id, model):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return "not_found"

        ai = LocalAI()
        ai.load_conversation(conversation)

        result = ai.set_model(model)

        if result != "success":
            return result

        conversation["model"] = ai.model
        self.manager.save_conversation(conversation)

        return "success"


    def clear_history(self, conversation_id):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return False

        ai = LocalAI()
        ai.load_conversation(conversation)
        ai.clear_history()

        conversation["messages"] = ai.messages

        self.manager.save_conversation(conversation)

        return True

    def list_conversations(self):
       return self.manager.list_conversations()

    def get_conversation(self, conversation_id):
        return self.manager.load_conversation(conversation_id)

    def get_models(self):
        ai = LocalAI()
        return ai.get_models()

    def delete_conversation(self, conversation_id):
       return self.manager.delete_conversation(conversation_id)