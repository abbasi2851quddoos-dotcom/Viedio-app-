import os, uuid, json, asyncio, requests
from flask import Flask, request, send_file, render_template_string
from openai import OpenAI
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, TextClip, CompositeVideoClip, concatenate_videoclips

app = Flask(__name__)
client = OpenAI(api_key=os.environ["GROQ_KEY"], base_url="https://api.groq.com/openai/v1")
PIXABAY = os.environ["PIXABAY_KEY"]
SIZE = (720, 1280)

PAGE = """
<meta name=viewport content='width=device-width,initial-scale=1'>
<h2>Prompt to video</h2>
<form method=post action=/make onsubmit="b.disabled=true;b.innerText='Making... wait 2 minutes'">
<textarea name=prompt rows=5 style='width:100%;font-size:18px'></textarea>
<button id=b style='font-size:18px;padding:10px'>Make video</button>
</form>
"""

@app.get("/")
def home():
    return render_template_string(PAGE)

def write_script(prompt):
    r = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content":
            "Write a short video script about: " + prompt +
            ". Reply as JSON: {\"scenes\":[{\"line\":\"one spoken sentence\",\"search\":\"2 word image search\"}]} with 10 scenes."}])
    return json.loads(r.choices[0].message.content)["scenes"]

def get_image(query, path):
    r = requests.get("https://pixabay.com/api/",
        params={"key": PIXABAY, "q": query, "orientation": "vertical", "per_page": 3, "image_type": "photo"}).json()
    if not r["hits"]:
        r = requests.get("https://pixabay.com/api/", params={"key": PIXABAY, "q": "nature", "per_page": 3}).json()
    url = r["hits"][0]["largeImageURL"]
    open(path, "wb").write(requests.get(url).content)

async def make_voice(text, path):
    await edge_tts.Communicate(text, "en-US-AriaNeural").save(path)

@app.post("/make")
def make():
    prompt = request.form["prompt"]
    work = "/tmp/" + uuid.uuid4().hex
    os.makedirs(work)
    clips = []
    for i, s in enumerate(write_script(prompt)):
        img, mp3 = f"{work}/{i}.jpg", f"{work}/{i}.mp3"
        get_image(s["search"], img)
        asyncio.run(make_voice(s["line"], mp3))
        audio = AudioFileClip(mp3)
        pic = ImageClip(img).set_duration(audio.duration + 0.3).resize(height=SIZE[1]).crop(x_center=ImageClip(img).resize(height=SIZE[1]).w/2, width=SIZE[0])
        sub = TextClip(s["line"], fontsize=44, color="white", stroke_color="black", stroke_width=2,
                       method="caption", size=(SIZE[0]-80, None)).set_position(("center", 0.75), relative=True).set_duration(pic.duration)
        clips.append(CompositeVideoClip([pic, sub]).set_audio(audio))
    out = work + "/out.mp4"
    concatenate_videoclips(clips).write_videofile(out, fps=24, codec="libx264", audio_codec="aac")
    return send_file(out, mimetype="video/mp4")
