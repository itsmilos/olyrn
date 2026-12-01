from ai import LocalAI, MODES
from conversation_manager import ConversationManager

def main():
    assistant = LocalAI()
    manager = ConversationManager()

    print("1. New conversation")
    print("2. Load existing conversation")

    choice = input("Choose an option: ")

    if choice == "1":
        conversation = manager.create_conversation(
            assistant.model,
            assistant.mode
        )

        print("\nNew conversation created.\n")

    elif choice == "2":
        conversations = manager.list_conversations()

        for item in conversations:
            print(item["id"], item["created_at"])

        conversation_id = input("\nEnter conversation ID: ")
        conversation = manager.load_conversation(conversation_id)

        if conversation:
            assistant.load_conversation(conversation)
            print("\nConversation loaded successfully.\n")

        else:
            print("\nConversation not found.\n")
            return

    else:
        print("Invalid option.")
        return

    print("Local AI Assistant")
    print("Type 'exit' to exit. \n")
    print("Type '/help' for commands. \n")

    while True:
        prompt = input("You: ")

        if prompt.lower() == "exit":
            break

        if prompt in MODES:
            assistant.set_mode(prompt)
            print(f"\nAI: {prompt} mode activated.\n")
            continue

        if prompt == "/clear":
            assistant.clear_history()
            print("Chat cleared.\n")
            continue

        if prompt == "/help":
            print("""
        Available commands:

        /software - Software development mode
        /tutor    - Python tutor mode
        /models   - Show installed Ollama models
        /creative - Creative writing mode
        /default  - Default assistant mode
        /clear    - Clear conversation history
        /help     - Show available commands
        exit      - Exit application
        """)
            continue

        if prompt == "/models":
            models = assistant.get_models()

            if models is not None:
                print("\nAvailable models:")

                for model in models:
                    print(f"- {model['name']}")

                print()
            continue

        if prompt.startswith("/model "):
            model_name = prompt.split(" ", 1)[1].strip()

            if assistant.set_model(model_name):
                print(f"\nAI model changed to {model_name}\n")

            continue

        if prompt == "/status":
            status = assistant.get_status()

            print("\n===== AI STATUS =====")
            print(f"Active model: {status['model']}")
            print(f"Current mode: {status['mode']}")
            print(f"Messages in history: {status['messages']}")
            print("=====================\n")

            continue

        assistant.chat(prompt)

        conversation["messages"] = assistant.messages
        conversation["model"] = assistant.model
        conversation["mode"] = assistant.mode

        manager.save_conversation(conversation)



if __name__ == "__main__":
    main()