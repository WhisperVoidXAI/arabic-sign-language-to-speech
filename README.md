<div align="center">

# 🤟 Sign ➜ Speech Studio

**Real-time hand-sign recognition that speaks Arabic — any webcam, no special hardware.**

**نظام ذكاء اصطناعي يحوّل إشارات اليد إلى صوت عربي مسموع في الوقت الحقيقي**

[![CI](https://github.com/WhisperVoidXAI/arabic-sign-language-to-speech/actions/workflows/ci.yml/badge.svg)](https://github.com/WhisperVoidXAI/arabic-sign-language-to-speech/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%E2%80%933.12-blue)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Hands-orange)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-5C3EE8)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

---

<div dir="rtl">

## ✨ ماذا يفعل المشروع؟

ارفع يدك بإشارة، فيتعرّف الكمبيوتر عليها وينطقها بصوت عربي.
المشروع مفتوح المصدر وهدفه أن يكون **جسرًا بين الصمّ والأشخاص الذين لا يعرفون لغة الإشارة**، ونقطة بداية عملية لتعلّم الرؤية الحاسوبية.

- 📷 يتتبّع يدك مباشرة من أي كاميرا (ويكتشف الكاميرا المتاحة تلقائيًا).
- ✋ يحدّد **21 نقطة** تمثّل مفاصل اليد.
- 🧠 يتعرّف على الإشارات التي علّمته إياها بنفسك خلال ثوانٍ، **بدون تدريب نموذج**.
- 🤚 يعمل باليد اليمنى واليسرى.
- 🔊 ينطق الكلمة بصوت عربي، دون أن تتجمّد الكاميرا.
- 🖥️ واجهة واحدة: الكاميرا ولوحة جانبية عربية تعرض الكلمة ونسبة الثقة وحالة كل إشارة.

الإشارات الافتراضية: **مرحبا، نعم، لا، شكراً، أحبك، من فضلك، آسف، وداعاً**. يمكنك تغييرها من ملف دون تعديل الكود.

---

## 🧠 كيف يعمل؟

```
الكاميرا ➜ MediaPipe Hands ➜ 21 نقطة ➜ بصمة رقمية ➜ KNN ➜ تثبيت ➜ صوت (gTTS)
```

1. **تتبّع اليد:** تعطي مكتبة MediaPipe Hands في كل إطار 21 نقطة لليد، لكل منها إحداثيات `x, y, z`.
2. **بصمة لا تتأثر بالمكان أو المسافة:** يصبح الرسغ نقطة الأصل، ثم تُقسم كل النقاط على طول راحة اليد.
   فتعطي الإشارة نفسها الأرقام نفسها تقريبًا أينما كانت يدك وأيًا كان بُعدها عن الكاميرا.
3. **التعرّف (KNN):** تُقارن البصمة الحالية بالأمثلة المحفوظة (40 مثالًا لكل إشارة)، ويُؤخذ تصويت أقرب 5 أمثلة.
   وتُقارن أيضًا بصورتها المعكوسة، فتعمل الإشارة بأي يد. وإذا كانت اليد بعيدة عن كل الأمثلة فلا ينطق شيئًا بدل أن يخمّن.
4. **النطق بثبات:** لا تُنطق الكلمة إلا بعد ثبات الإشارة **8 إطارات متتالية**، ومرة واحدة فقط لكل إشارة.
   يتم النطق في خيط منفصل، وتُحفظ الأصوات في `tts_cache/` لتعمل فورًا في المرات التالية.

---

## ⚙️ التثبيت

> يتطلب **Python 3.10 أو 3.11 أو 3.12**. المشروع يستخدم واجهة `mediapipe.solutions`
> التي أُزيلت من الإصدار 0.10.30، لذلك يحدد `requirements.txt` نطاق الإصدارات المناسب تلقائيًا.

```bash
git clone https://github.com/WhisperVoidXAI/arabic-sign-language-to-speech.git
cd arabic-sign-language-to-speech

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## ▶️ التشغيل

```bash
python sign_studio.py
```

ستفتح نافذة بملء الشاشة وسيقول البرنامج **"جاهز"**.

### خيارات سطر الأوامر

| الخيار | الوصف |
|---|---|
| `--camera 1` | اختيار كاميرا معيّنة (الافتراضي: أول كاميرا تعمل) |
| `--labels examples/labels.txt` | ملف إشاراتك (سطر لكل إشارة، حتى 9 إشارات)، أو ملف JSON |
| `--model my_signs.json` | مكان حفظ الإشارات المتعلَّمة |
| `--threshold 0.5` | أقل = أدق وأكثر تشددًا، أكبر = يتعرّف بسهولة أكبر |
| `--stable-frames 8` | عدد الإطارات قبل النطق |
| `--samples 40` | عدد الأمثلة لكل إشارة عند التعليم |
| `--lang en` | لغة النطق |
| `--windowed` | التشغيل في نافذة بدل ملء الشاشة |

## 🎮 أزرار التحكم

| الزر | الوظيفة |
|---|---|
| `T` | وضع التعليم (ثم اختر رقم الإشارة) |
| `1` – `9` | اختيار الإشارة التي تريد تعليمها |
| `S` | حفظ الإشارات |
| `C` | مسح كل الإشارات |
| `F` | تشغيل أو إلغاء ملء الشاشة |
| `Q` / `Esc` | خروج |

## 🧑‍🏫 تعليم إشارة جديدة

1. اضغط `T`.
2. اضغط رقم الإشارة من القائمة (مثلًا `1` لـ "مرحبا").
3. اثبت على الإشارة أمام الكاميرا حتى يمتلئ الشريط **40/40**، وحرّك يدك قليلًا (اقترب وابتعد وأمِلها) ليتعلّم من زوايا مختلفة.
4. يحفظ البرنامج تلقائيًا، وينطق اسم الإشارة، ثم يعود إلى وضع التعرّف.

---

## 📁 هيكل المشروع

</div>

```
arabic-sign-language-to-speech/
├── sign_studio.py          # launcher: python sign_studio.py
├── sign_speech/
│   ├── app.py              # camera loop, teach / recognise modes, key handling
│   ├── features.py         # landmarks → invariant 63-d vector, mirroring
│   ├── classifier.py       # KNN sign bank, atomic JSON save, v1 file compatibility
│   ├── stabilizer.py       # speak once, only after N stable frames
│   ├── speech.py           # background gTTS + pygame, cache, offline fallback
│   ├── ui.py               # Arabic RTL side panel (Pillow)
│   └── config.py           # defaults + command-line options
├── examples/labels.txt     # custom label file example
└── tests/                  # pytest (no camera or MediaPipe needed)
```

<div dir="rtl">

## 🧪 الاختبارات

</div>

```bash
pip install -r requirements-dev.txt
ruff check .
pytest
```

<div dir="rtl">

تغطي الاختبارات ثبات البصمة عند تحريك اليد أو تكبيرها، والتعرّف وعكس اليد، ورفض الإشارات غير المعروفة،
والحفظ والتحميل (بما في ذلك ملفات الإصدار الأول)، ومنطق النطق، والإعدادات، ورسم الواجهة.

## 🚧 حدود المشروع الحالية

- يتعرّف على **إشارات ثابتة بيد واحدة** فقط، وليس الإشارات المتحركة أو باليدين.
- يحتاج gTTS إلى **اتصال بالإنترنت** في أول مرة تُنطق فيها كل كلمة. إذا ثبّتَّ `pyttsx3` فسيُستخدم تلقائيًا عند عدم وجود إنترنت.
- لغة الإشارة الحقيقية أغنى بكثير (حركة، تعابير وجه، يدان)، وهذا المشروع خطوة تعليمية أولى.

## 💡 أفكار للتطوير

- دعم **الإشارات المتحركة** بنموذج تسلسلي (LSTM / Transformer).
- دعم **اليدين** معًا.
- تكوين **جمل كاملة** من عدة إشارات.
- تطبيق جوال.

## 🤝 المساهمة

الأفكار والتحسينات مرحّب بها. افتح Issue أو Pull Request، وإذا أفادك المشروع فلا تنسَ ⭐.

</div>

---

## English summary

**Sign ➜ Speech Studio** recognises static hand signs from any webcam and speaks them aloud in Arabic.

- **Tracking:** MediaPipe Hands, 21 landmarks per frame
- **Features:** wrist-centred, scale-normalised 63-d vector (position and distance invariant)
- **Classifier:** KNN (k=5) over 40 samples per sign, mirror matching for either hand, distance threshold to reject unknown poses
- **Speech:** gTTS + pygame on a background thread with an on-disk cache and an optional offline `pyttsx3` fallback; each sign is spoken once after it is held for 8 frames
- **UI:** OpenCV window with a right-to-left Arabic side panel
- **Engineering:** modular package, CLI options, camera auto-detection, atomic saves, unit tests and CI

```bash
pip install -r requirements.txt   # Python 3.10 – 3.12
python sign_studio.py --help
```

## License

[MIT](LICENSE)
