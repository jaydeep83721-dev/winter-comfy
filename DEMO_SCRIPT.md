# Demo Video Script (< 3 Minutes — Winter Hacks)

Target runtime: **2:40** (upload to YouTube as Public or Unlisted; test in an incognito window before submitting).

## 0:00 – 0:25 | The Hook & Problem
- Open on the full-bleed hero and scroll down to the indented editorial headline.
- Say: *"Every December, millions of Indians travel from 14°C winters in UP to 28°C afternoons in Bengaluru—and end up sweating on arrival or freezing at 3 AM on the train. Layerline solves multi-climate packing using LocalStack AWS services and local Ollama vision AI."*

## 0:25 – 1:10 | Live Multi-Photo Upload + Fabric Detection
- Upload 3–4 clothing photos (e.g., hoodie, cotton tee, puffer, cap) or add quick chips.
- Show the detected **estimated fabric** (cotton/fleece/nylon/wool), **warmth score**, and the **1-tap fabric override** selector.
- Briefly highlight honest framing: *"Photos can't guarantee 100% fiber content, so we show an estimated tag with a 1-tap override."*

## 1:10 – 1:55 | Transit-Shift Packing Plan
- Enter **Lucknow → Bengaluru**, **Overnight AC Train**, **4 Days**, **Casual**.
- Show the monumental climate-shift numeral, the **01 / 02 / 03 Peel-Off Timeline**, the **Bag Split** (Carry-On vs. Main Suitcase), and the **Min / Recommended / Max + 1 Buffer** card.
- Flip Activity to **Camping** to show the buffer and missing-gap warning adapt live.
- Click **Copy WhatsApp Checklist** to show the parent-friendly output.

## 1:55 – 2:35 | Proof It Runs on AWS (LocalStack)
- Switch to terminal and run:
  ```bash
  aws --endpoint-url=http://localhost:4566 s3 ls s3://layerline-closet-photos --recursive
  aws --endpoint-url=http://localhost:4566 dynamodb scan --table-name LayerlineCloset
  ```
- Point out your real `boto3` S3 + DynamoDB integration and Ollama local vision pipeline running with zero cloud spend.

## 2:35 – 2:45 | Wrap
- Briefly show the GitHub repo URL and mention who can use it (students heading home for winter break and parents traveling between climates).
