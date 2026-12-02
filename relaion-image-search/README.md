# Re-LAION Image Search

Search and download images from the [Re-LAION-2B multilingual](https://huggingface.co/datasets/laion/relaion2B-multi-research) dataset by filtering on a word in their captions.

The script samples **random chunks from the whole dataset**, so each run returns different images, and it never downloads the same image twice into the same folder.

## Requirements

- Windows with [Python 3.10 or newer](https://www.python.org/downloads/)
  (when installing, tick **"Add Python to PATH"**)
- A [Hugging Face](https://huggingface.co) account

## Setup

1. Download this project: green **Code → Download ZIP** button, then unzip it.
2. Go to the [dataset page](https://huggingface.co/datasets/laion/relaion2B-multi-research) and **accept the access conditions**.
3. Create a **Read** token at https://huggingface.co/settings/tokens
4. Open PowerShell in the project folder and run:
   ```
   pip install -r requirements.txt
   hf auth login
   ```
   Paste your token when asked (it won't be visible while you paste, that's normal).

## Usage

### Easy way

Double-click **`SearchImages.bat`** and answer the questions:

- **Word** to search for
- **How many** images to download
- **Search mode**:

| Mode | Matches | Example for `smooth` |
|------|---------|----------------------|
| 1 | Caption is only the word | "Smooth" ✅ · "smooth stone" ❌ |
| 2 | Whole word inside a sentence (default) | "a smooth stone" ✅ · "smoothie" ❌ |
| 3 | Any caption containing the text | "a smooth stone" ✅ · "smoothie" ✅ |

When it finishes, the folder with the images opens automatically.

### From the terminal

```
python search_images.py "smooth" 100 2
```

Arguments: `word`, `count` (default 100), `mode` (default 2).

## Output

Images are saved in a folder named after the word:

| Mode | Folder |
|------|--------|
| 1 | `smooth_only/` |
| 2 | `smooth/` |
| 3 | `smooth_contains/` |
| no word | `images/` |

Each folder contains a `captions.csv` file with the file name, original URL and caption of every image. Running the same search again **adds new images** to the folder without repeating old ones.

## Notes

- Each dataset chunk is large, so reading one can take a while depending on your connection. Rare words (and mode 1) need more chunks and are slower.
- Many URLs in the dataset are old and no longer work, so failed downloads are normal.
- To stop the script, press `Ctrl + C` or close the window.

## Disclaimer

- The Re-LAION dataset is intended for **research purposes**. Every user must accept its conditions on Hugging Face with their own account.
- Images are hosted on third-party websites: they may be copyrighted and may include content that is not suitable for all audiences.
- This project only provides a search tool; it does not host or redistribute any images.
