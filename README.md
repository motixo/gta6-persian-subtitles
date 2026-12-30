# GTA VI — Persian Subtitles

[English](#english) | [فارسی](#فارسی)

---

## English

A standalone **Persian subtitles** plugin for **Grand Theft Auto VI** (VODKA native mod loader) — dialogue-only by default, with an optional full-game translation mode.

> **Note:** This repository does **not** contain any game files. You must provide your own legal copy of the game.

### Features

- **Subtitles only by default** (`mode = dialogue`) — keeps menus, HUD, button prompts, and hints in English (or set `mode = all` for full Persian text).
- **Original UI fonts preserved** — injects only the needed Persian glyphs at runtime so the game's English typography stays untouched.
- **Lightweight & editable** — ships with a compact ~14 MB `persian_subtitles.zip` containing a plain UTF-8 `subtitles.tsv`.
- **Drop-in standalone plugin** — zero changes required to `vodka`.

### Installation

1. Download **`gta6-persian-subtitles-v1.0.0.zip`** from [Releases](https://github.com/motixo/gta6-persian-subtitles/releases/latest).
2. Extract all 3 files into the **`mods`** folder next to `vodka.exe` (or your `LARP_MODS_DIR`):
   ```text
   mods/
   ├── persian_subtitles.dll
   ├── persian_subtitles.zip
   └── persian_subtitles.ini
   ```
3. Launch the game normally (make sure `LARP_NO_MODS` is not set to `1`).

### Settings (`persian_subtitles.ini`)

| Key | Default | Description |
| --- | --- | --- |
| `mode` | `dialogue` | `dialogue` = subtitles only · `all` = translate all matched game text |
| `swap_font` | `1` | `1` = merge Persian glyphs into original fonts · `0` = off |
| `pack_path` | *(empty)* | Auto-discovers `persian_subtitles.zip` beside the DLL |
| `debug_log` | `0` | `1` = write `persian_subtitles.log` beside the DLL |

<details>
<summary><b>Advanced: Editing Subtitles, Extra Filters, Building & Troubleshooting</b></summary>

#### Editing Subtitles
1. Unzip `persian_subtitles.zip`.
2. Edit `subtitles.tsv` in any UTF-8 editor (keep the `XXXXXXXX<TAB>text` format with no line breaks inside entries).
3. Re-zip `subtitles.tsv` and `persian_font.gfx` as `persian_subtitles.zip` beside the DLL.

Since `subtitles.tsv` uses Scaleform visual-LTR presentation forms, you can use `tools/motixo_codec.py` (Python 3 stdlib, no dependencies) to decode into logical UTF-8, edit, and repack:

```bash
python tools/motixo_codec.py decode --in persian_subtitles.zip --out subtitles-editable.tsv
python tools/motixo_codec.py encode --in subtitles-editable.tsv --base-zip persian_subtitles.zip --out subtitles.tsv --out-zip persian_subtitles_new.zip
```

#### Extra INI Filters
- `allow_caller` — `both` (default), `gettext`, or `textobj` (fallback heuristic mode).
- `allow_banks` / `deny_banks` — comma-separated bank IDs (decimal or `0x` hex).
- `allow_vtables` / `deny_vtables` — comma-separated vtable RVAs.

#### Building from Source (Linux cross-compile)
Requirements: `clang`, `llvm-lib`, `lld-link`.

```bash
# Build DLL (set MODS_DIR=... to auto-install)
bash build.sh

# Run host unit tests
clang -O2 -Wall -Wextra -Werror -std=c11 \
  mem.c pack.c gfx_merge.c zip_pack.c filter.c tests/test_host.c -o /tmp/test_host
/tmp/test_host

# Run Python codec tests
python3 -m unittest discover -s tests -p "test_*.py" -v
```

#### Troubleshooting
Set `debug_log = 1` in `persian_subtitles.ini`, launch the game once, and check `persian_subtitles.log` inside `mods/` for:
- `loaded persian_subtitles.zip`
- `all hooks active and ready`
- `font merge OK: orig_fonts=17 matched=17 modified=17 ...`

</details>

### Credits & License

- Translation data & Persian glyphs come from the community **GTA VI PS5 Persian Patch v1.1.0** authors.
- Built for the **VODKA** native mod loader.
- Licensed under [MIT](LICENSE). Unofficial project, not affiliated with Rockstar Games or Take-Two Interactive. No game files are included.

---

## فارسی

پلاگین **زیرنویس فارسی** برای بازی **Grand Theft Auto VI** (قابل اجرا با **VODKA**). به‌صورت پیش‌فرض فقط دیالوگ‌ها فارسی می‌شوند و اگر دوست داشتید می‌توانید کل بازی را هم فارسی کنید.

> **توجه:** هیچ‌کدام از فایل‌های خود بازی در این مخزن نیست و باید نسخه قانونی بازی را خودتان داشته باشید.

### ویژگی‌ها

- **فقط دیالوگ‌ها (به‌صورت پیش‌فرض)** — با `mode = dialogue` منوها، HUD، دکمه‌ها و راهنماها انگلیسی می‌مانند و با `mode = all` کل متن‌های بازی فارسی می‌شود.
- **فونت اصلی بازی دست نمی‌خورد** — حروف فارسی فقط در لحظه اجرا به فونت بازی اضافه می‌شوند تا ظاهر نوشته‌های انگلیسی دقیقاً مثل قبل بماند.
- **کم‌حجم و قابل ویرایش** — بسته `persian_subtitles.zip` حدود ۱۴ مگابایت است و داخلش یک فایل متنی ساده (`subtitles.tsv`) قرار دارد که به‌راحتی می‌توانید ویرایشش کنید.
- **نصب راحت و مستقل** — هیچ نیازی به تغییر دادن فایل‌های `vodka` نیست.

### آموزش نصب

1. فایل **`gta6-persian-subtitles-v1.0.0.zip`** را از بخش [Releases](https://github.com/motixo/gta6-persian-subtitles/releases/latest) دانلود کنید.
2. فایل‌های داخلش را در پوشه **`mods`** کنار `vodka.exe` (یا مسیری که در `LARP_MODS_DIR` تنظیم کرده‌اید) کپی کنید:
   ```text
   mods/
   ├── persian_subtitles.dll
   ├── persian_subtitles.zip
   └── persian_subtitles.ini
   ```
3. بازی را مثل همیشه اجرا کنید (مطمئن شوید `LARP_NO_MODS=1` فعال نباشد).

### تنظیمات (`persian_subtitles.ini`)

| تنظیم | پیش‌فرض | کاربرد |
| --- | --- | --- |
| `mode` | `dialogue` | `dialogue` فقط زیرنویس دیالوگ‌ها · `all` ترجمه کل متن‌های بازی |
| `swap_font` | `1` | `1` اضافه کردن حروف فارسی به فونت اصلی · `0` خاموش |
| `pack_path` | *(خالی)* | فایل `persian_subtitles.zip` کنار DLL را خودکار پیدا می‌کند |
| `debug_log` | `0` | `1` برای عیب‌یابی، فایل `persian_subtitles.log` می‌سازد |

<details>
<summary><b>تنظیمات پیشرفته: ویرایش زیرنویس، فیلترها، بیلد از سورس و عیب‌یابی</b></summary>

#### ویرایش زیرنویس‌ها
1. فایل `persian_subtitles.zip` را از حالت فشرده خارج کنید.
2. فایل `subtitles.tsv` را با هر ادیتوری که از UTF-8 پشتیبانی می‌کند باز و ویرایش کنید (قالب `XXXXXXXX<TAB>متن` را حفظ کنید و وسط یک خط Enter نزنید).
3. دو فایل `subtitles.tsv` و `persian_font.gfx` را دوباره با نام `persian_subtitles.zip` زیپ کنید و کنار DLL بگذارید.

چون `subtitles.tsv` با حروف چپ‌به‌راستِ Scaleform ذخیره شده، می‌توانید برای تبدیل به فارسی عادی، ویرایش و بسته‌بندی مجدد از `tools/motixo_codec.py` (فقط پایتون ۳، بدون نیاز به کتابخانهٔ خارجی) استفاده کنید:

```bash
python tools/motixo_codec.py decode --in persian_subtitles.zip --out subtitles-editable.tsv
python tools/motixo_codec.py encode --in subtitles-editable.tsv --base-zip persian_subtitles.zip --out subtitles.tsv --out-zip persian_subtitles_new.zip
```

#### فیلترهای اضافه در INI
- `allow_caller` — یکی از مقادیر `both` (پیش‌فرض)، `gettext` یا `textobj`.
- `allow_banks` / `deny_banks` — شماره بانک‌ها جداشده با کاما (دهدهی یا هگز با `0x`).
- `allow_vtables` / `deny_vtables` — آدرس‌های RVA جدول‌های vtable جداشده با کاما.

#### بیلد از سورس (لینوکس)
پیش‌نیازها: `clang`، `llvm-lib` و `lld-link`.

```bash
# ساخت DLL (با دادن MODS_DIR=... خودش داخل پوشه mods کپی می‌کند)
bash build.sh

# اجرای تست‌ها
clang -O2 -Wall -Wextra -Werror -std=c11 \
  mem.c pack.c gfx_merge.c zip_pack.c filter.c tests/test_host.c -o /tmp/test_host
/tmp/test_host

# اجرای تست‌های کدک پایتون
python3 -m unittest discover -s tests -p "test_*.py" -v
```

#### عیب‌یابی
مقدار `debug_log = 1` را در `persian_subtitles.ini` بگذارید، بازی را یک بار اجرا کنید و در `persian_subtitles.log` (داخل پوشه `mods/`) دنبال این خط‌ها بگردید:
- `loaded persian_subtitles.zip`
- `all hooks active and ready`
- `font merge OK: orig_fonts=17 matched=17 modified=17 ...`

</details>

### قدردانی و مجوز

- متن ترجمه و فونت فارسی برگرفته از **پچ فارسی نسخه PS5 بازی GTA VI (v1.1.0)** است.
- ساخته‌شده برای **VODKA**.
- منتشرشده تحت مجوز [MIT](LICENSE). این پروژه غیررسمی است، ارتباطی با Rockstar Games یا Take-Two Interactive ندارد و هیچ فایلی از خود بازی در آن قرار داده نشده است.
