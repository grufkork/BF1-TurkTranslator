from PIL import ImageGrab
import requests

import time
import cv2

from libretranslatepy import LibreTranslateAPI

from google import genai
from google.genai import types

import easyocr
import numpy as np

import Levenshtein

# CONFIG
hookurl = "WEBHOOK_URL"
google_ai_api_key = "GEMMA_API_KEY"
translate_langs = ['tr', 'ru', 'uk', 'de', 'fr', 'es', 'it']



print("Starting")

lt = LibreTranslateAPI("http://localhost:5000")

client = genai.Client(
    api_key=google_ai_api_key,
)

def is_turkish(text):
    res = lt.detect(text)
    if res and res[0]['language'] == 'tr':
        return True
    return False


def handle_new_message(msg):
    if is_turkish(msg):
        print("Is turkish")
        return translate(msg)
    else:
        print("Not turkish")
        return False


seen_strings = []
print("Loading OCR models")
trreader = easyocr.Reader(['en', 'tr'], gpu=True)
rureader = easyocr.Reader(['en', 'ru'], gpu=True)

def main():

    # pytesseract.pytesseract.tesseract_cmd = r"D:\ProgramFiles\Tesseract\tesseract.exe"
    # print(handle_new_message("sitkir mi̇naoğlu"))
    # w = cv2.inRange(img, (190, 190, 190), (230, 230, 230))
    # b = cv2.inRange(img, (180, 150, 128), (255, 200, 170))
    # r = cv2.inRange(img, (135, 130, 174), (160, 155, 230))
    # res = cv2.dilate(r + b + w, None, iterations=0)
    # res = cv2.blur(res, (2, 2))
    # res = cv2.inRange(res, 80, 255)
    # cv2.imshow("res", res)
    # cv2.waitKey(0)


    # rawtext = pytesseract.image_to_string(res)
    # print(rawtext)
    # messages = clean_text(rawtext)
    # print(messages)

    # for path in os.listdir("./data"):
    #     # print("Processing " + path)
    #     img = cv2.imread("./data/" + path)
    #     process_image(img)
    #     # print (seen_strings)





    # translate("siktir mi̇naoğlu")
    
    print("Starting OCR loop...")
    time.sleep(3)
    while True:
        print("Taking screenshot...")
        pilimage = ImageGrab.grab(bbox=(10, 10, 500, 350)).convert("RGB")  # X1,Y1,X2,Y2
        # screengrab.show()
        cvimage = cv2.cvtColor(np.array(pilimage), cv2.COLOR_RGB2BGR)
        process_image(cvimage)
        # pilimage.save("./data/img" + str(int(time.time())) + ".png")
        # time.sleep(10)
        # continue
        # # im.show()
        # # return
        #
        # print("Performing OCR...")
        # text: str = pytesseract.image_to_string(im, lang="eng")
        # lines = text.split("\n")
        # for line in lines:
        #     line = line.strip()
        #     if line and line not in seen_strings:
        #         print("New line detected: " + line)
        #         print("Is Turkish: " + str(is_turkish(line)))
        #         seen_strings.append(line)
        #         # handle_new_message(line)
        
        # sleep 1 sec
        time.sleep(5)


def process_image(image):
    # print("OCRing")
    tr = trreader.readtext(image, detail=0)
    ru = rureader.readtext(image, detail=0)
    # for line in tr:
    #     print(line)
    tr = clean_text(tr)
    ru = clean_text(ru)


    messages = []
    for line in tr + ru:
        if line not in messages:
            messages.append(line)

    for msg in messages:
        split = msg.split(":", 1)
        author = split[0].strip()
        content = split[1].strip()

        comparified = comparify_string(content)

        found = False
        for i in range(len(seen_strings)):
            ratio = Levenshtein.ratio(comparified, seen_strings[i][0])
            # print("Ratio:", ratio)
            # if comparified == seen_strings[i][0]:
            if ratio > 0.9:
                found = True
                seen_strings[i][1] += 1
                if seen_strings[i][1] == 3:
                    print()
                    print(f"[{author}] (x{seen_strings[i][1]}): {content}")
                    try:
                        langs = lt.detect(content)
                        toprint = ", ".join([f"{l['language']} ({l['confidence']:.1f}%)" for l in langs])
                        print("Detected languages: " + toprint)

                        lang = has_lang(langs)
                        if lang is not None:
                            print("Translating...")
                            translation = translate(content).strip()
                            msg = "<" + lang + "> " + author + ": " + translation + "\n(" + content + ")"
                            print("Posting: " + msg)
                            post_webhook(msg)
                            continue

                    except Exception as e:
                        print("Error detecting language:", e)
                        seen_strings[i][1] -= 1

                    break
        if not found:
            seen_strings.append([comparified, 1])

    while len(seen_strings) > 500:
        seen_strings.pop(0)

def has_lang(langs):
    for lang in langs:
        if lang['language'] in translate_langs:
            return lang['language']
    return None

def clean_text(lines):
    messages = []
    i = 0
    found_first = False
    while i < len(lines):
        line = lines[i].strip()
        # line = line.replace("0", "o")
        if ":" in line:
            found_first = True
            messages.append(line)
        else:
            if found_first:
                messages[-1] += " " + line
        i += 1
    return messages

def comparify_string(text):
    text = text.lower()
    text = text.replace("0", "o")
    text = text.replace("1", "i")
    text = text.replace("l", "i")
    text = text.replace("5", "s")
    return text



def translate(msg):
    # print("Translating message: " + msg)

    # model = "gemini-2.5-flash-lite"
    model = "gemma-3-27b-it"
    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text="Translate the chat message \"" + msg + "\" to English, preserving the meaning rather than literal translation. Correct any misspellings the user may have made before translating. Do not censor profanities. Only respond with the translation and nothing more."),
            ],
        ),
    ]
    generate_content_config = types.GenerateContentConfig(
        # thinking_config = types.ThinkingConfig(
        #     thinking_budget=0,
        # ),
    )

    res = ""

    for chunk in client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=generate_content_config,
    ):
        # print(chunk.text, end="")
        if chunk.text:
            res += chunk.text
    return res

def post_webhook(content):
    data = {
        "content": content
    }
    requests.post(hookurl, json=data)


if __name__ == "__main__":
    main()


#  !uv run main.py
