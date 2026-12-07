from ai import LocalAI
from conversation_manager import ConversationManager

class ChatService:
    def __init__(self):
        self.ai = LocalAI()
        self.manager = ConversationManager()
        self.current_conversation = None



    def create_conversation(self):
        conversation = self.manager.create_conversation(
            self.ai.model,
            self.ai.mode,
        )

        self.current_conversation = conversation

        self.manager.save_conversation(conversation)

        return conversation


    def load_conversation(self, conversation_id):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return False

        self.ai.load_conversation(conversation)

        self.current_conversation = conversation

        return True

    def send_message(self, conversation_id, prompt):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return "not_found"

        self.ai.load_conversation(conversation)
        answer = self.ai.chat(prompt)

        if answer is None:
            return "ollama_unavailable"

        conversation["messages"] = self.ai.messages

        self.manager.save_conversation(conversation)

        return answer


    def set_mode(self, conversation_id, mode):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return False

        self.ai.load_conversation(conversation)
        self.ai.set_mode(mode)

        conversation["mode"] = self.ai.mode
        conversation["messages"] = self.ai.messages

        self.manager.save_conversation(conversation)

        return True


    def set_model(self, conversation_id, model):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return "not_found"

        self.ai.load_conversation(conversation)

        result = self.ai.set_model(model)

        if result != "success":
            return result

        conversation["model"] = self.ai.model
        self.manager.save_conversation(conversation)

        return "success"


    def clear_history(self, conversation_id):
        conversation = self.manager.load_conversation(conversation_id)

        if conversation is None:
            return False

        self.ai.load_conversation(conversation)
        self.ai.clear_history()

        conversation["messages"] = self.ai.messages

        self.manager.save_conversation(conversation)

        return True

    def list_conversations(self):
       return self.manager.list_conversations()

    def get_conversation(self, conversation_id):
        return self.manager.load_conversation(conversation_id)

    def get_models(self):
        return self.ai.get_models()

    def delete_conversation(self, conversation_id):
       return self.manager.delete_conversation(conversation_id)