

def register(app):
    @app.cli.group()
    def chat_bot():
        """Chat bot commands."""
        pass

    @chat_bot.command()
    def start():
        """Start chat bot."""

        chat_bot.start()

    @chat_bot.command()
    def stop():
        """Stop chat bot."""
        chat_bot.stop()
