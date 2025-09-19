# TurkTranslator
Stupid script for translating the Battlefield 1 chat into English.

Flow: 
- Pillow to screenshot chat (upper left corner of main screen) -> 
- easyocr in turkish/english and russian(cyrillic)/english to text -> 
- Find chat messages, split into content and name. Use Levenshtein text similarity to filter out any small OCR errors ->
- Local LibreTranslate to identify language -> 
- If in Turkish/Russian/German etc., translate all the nuance of the profanities using Gemma.

I chose the Gemma model because it has the most lenient ratelimits, and it doesn't really have to be that clever.

## Requirements & Setup
uv should probably handle most packages. You might want to change what CUDA version you are using in `pyproject.toml`, or remove the dependency completely to just run on OCR on the CPU instead. It's about 3GB to download, and CPU seems to run decently quickly as well.

You also need to have a LibreTranslate server running on "http://localhost:5000". Just do `pip install libretranslate` and then if your path is set up correctly, you can just run `libretranslate` in a terminal. Default settings should work - I haven't changed anything on my install.

In the beginning of `main.py` you need to enter a Google AI key. Get one from Google AI studio. You also need put a Discord webhook URL to send any translated non-English messages there (though you can see them in the terminal output as well). You can also add more languages to translate.

## Usage
Have LibreTranslate running, and then just run `uv run main.py` in this directory.

For best results, press "H" in game to always have the chat open. 

## Limitations
The OCR sometimes misses ':' which is used to split the name from the message, in which case messages get merged and might be translated multiple times. Small OCR errors should be filtered out. Messages are only registered after seeing the same message thrice. 

## Todo
When checking for text similarity, don't use the first message (which might be incorrectly OCR'd) but the most common one.
