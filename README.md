<div style="background-image: url('laptop-poc.png'); background-size: cover; background-repeat: no-repeat; background-position: center;">

# Bringing Alienware 17 R4 to Life

A practical "How To" guide for expanding the local AI capabilities of an **Alienware 17 R4** (32GB RAM, NVIDIA GeForce GTX 1070 8GB) using a **Thunderbolt 3 external GPU (eGPU) enclosure** and a **16GB AMD Radeon RX 9060 XT** graphics card—without upgrading or relying on NVIDIA hardware.

---

## Why an eGPU + 16GB AMD Card?

* **Soldered Internal GPU:** On the Alienware 17 R4, the internal graphics are soldered to the motherboard and cannot be swapped internally.
* **Thunderbolt 3 Expansion:** Using a Thunderbolt 3 eGPU enclosure lets you connect a desktop-class 16GB AMD Radeon RX 9060 XT over Thunderbolt 3 so local AI models (such as 12B–14B models in Ollama) have more VRAM headroom.
* **Offloading Without Disabling Your Display:** Your laptop can continue driving your main screen while Ollama is configured to target the external AMD GPU and bypass the internal GTX 1070.

---

</div>

## Components Needed & Pricing

The **Sonnet eGPU Breakaway Box 750ex** supports graphics cards up to **312mm x 160mm x 55mm** and provides a **750W power supply**. Below are the core components and prices found:

### 1. External GPU Enclosure
* **Sonnet eGPU Breakaway Box 750ex (GPU-750WEX-TB3)**
  * **Price:** **$399.99**
  * **Store URL:** [Sonnet Store — eGPU Breakaway Box 750ex](https://www.sonnetstore.com/products/egpu-breakaway-box-750ex)

### 2. 16GB AMD Radeon RX 9060 XT Graphics Cards
* **SAPPHIRE PULSE Radeon RX 9060 XT 16GB GDDR6**
  * **Price:** **$749.99** (Newegg listing; also listed at **$749.99** on Walmart)
  * **Store URLs:**
    * [Newegg — SAPPHIRE PULSE Radeon RX 9060 XT 16GB](https://www.newegg.com/sapphire-tech-pulse-11350-03-20g-radeon-rx-9060-xt-16gb-graphics-card-double-fans/p/N82E16814202457)
    * [Walmart — Sapphire RX 9060 XT Gaming 16GB](https://www.walmart.com/ip/Sapphire-RX-9060-XT-Gaming-16GB-GDDR6-Graphics-Card/16998815592)
* **GIGABYTE Gaming Radeon RX 9060 XT 16GB GDDR6**
  * **Price:** **$749.99** on Newegg / **$759.99** on Best Buy
  * **Store URLs:**
    * [Newegg — GIGABYTE Gaming Radeon RX 9060 XT 16GB](https://www.newegg.com/gigabyte-gv-r9060xtgaming-oc-16gd-radeon-rx-9060-xt-16gb-graphics-card-triple-fans/p/N82E16814932806)
    * [Best Buy — GIGABYTE Radeon RX 9060 XT GAMING OC 16G](https://www.bestbuy.com/product/gigabyte-radeon-rx-9060-xt-gaming-oc-16g-gddr6-pci-express-5-0-graphics-card-black/J3ZW9X7XQS/sku/6633162)
* **XFX Swift AMD Radeon RX 9060 XT 16GB GDDR6**
  * **Price:** **$749.99** on Newegg (check Best Buy for current promotional pricing, which has fluctuated around **$539.99–$749.99**)
  * **Store URLs:**
    * [Newegg — XFX Swift Radeon RX 9060 XT 16GB](https://www.newegg.com/xfx-swift-rx-96tsw16bq-radeon-rx-9060-xt-16gb-graphics-card-double-fans/p/N82E16814150914)
    * [Best Buy — XFX Swift AMD Radeon RX 9060 XT 16GB](https://www.bestbuy.com/site/searchpage.jsp?id=pcat17071&st=9060%20xt)

### Estimated Hardware Subtotal
* **$399.99** (Sonnet eGPU Breakaway Box 750ex) + **$749.99** (16GB RX 9060 XT) = **$1,149.98** (before taxes and any store-specific shipping/promotions).<br>
**NOTE:**  I have broken down the actual cost for this project here: [Project Cost Summary](project-cost-summary.md)
---

## Step-by-Step Setup & GPU Offloading Guide

### Step 1: Assemble the eGPU and Connect to the Alienware 17 R4
1. Power down both the eGPU enclosure and your Alienware 17 R4.
2. Open the Sonnet eGPU Breakaway Box 750ex enclosure
3. Seat the **Radeon RX 9060 XT 16GB** firmly into the PCIe slot.
4. Attach the enclosure's PCIe power cable(s) to the graphics card.
5. Close the enclosure.
6. Connect the Thunderbolt 3 cable between the enclosure and the **Thunderbolt 3** port on your Alienware 17 R4.
   * *Tip:* If you run Linux, connect and power on the eGPU before booting the laptop so the PCIe bus enumerates cleanly at startup.

![Setup Diagram](setup-diagram.png)

### Step 2: Authorize the Thunderbolt Device
* **Windows:** Open **Thunderbolt Control Center** (or respond to the connection prompt) and set the Sonnet enclosure to **Always Connect**.
* **Linux (Ubuntu/Debian):** Authorize the device in **Settings → Thunderbolt** or enroll it via `boltctl`.

### Step 3: Install Graphics Drivers for Compute
* **Windows:** Install the current **AMD Software: Adrenalin Edition** driver so the RX 9060 XT is recognized and exposed via Vulkan/compute APIs.
* **Linux:** Install AMD's `amdgpu` / ROCm packages (`amdgpu-install`) and add both you and the `ollama` service user to the `render` and `video` groups:
  ```bash
  sudo usermod -aG render,video $USER
  sudo usermod -aG render,video ollama
  ```
  Log out and back in for group permissions to take effect (then `sudo systemctl restart ollama` so the service picks up the new groups).

### Step 4: Configure Ollama to Offload to the AMD GPU
To direct Ollama away from the internal NVIDIA GTX 1070 and use the external AMD card:

1. **Hide the NVIDIA GPU from CUDA detection** by setting `CUDA_VISIBLE_DEVICES=-1`:
   * **Linux (`systemd` service):** Run `sudo systemctl edit ollama` and add (keep your existing `OLLAMA_MODELS` line if you have one — the file merges, don't delete it):
     ```ini
     [Service]
     Environment="CUDA_VISIBLE_DEVICES=-1"
     Environment="OLLAMA_MODELS=/mnt/data/ollama/models"
     ```
     Replace `/mnt/data/ollama/models` with your actual drive path if different.
     Then reload and restart the service:
     ```bash
     sudo systemctl daemon-reload
     sudo systemctl restart ollama
     ```
   * **Windows (Environment Variables):** Open **Edit the system environment variables → Environment Variables**, create a variable named `CUDA_VISIBLE_DEVICES` with value `-1`, and restart the Ollama application/service.

2. **Verify GPU offloading:**
   * Start a model in Ollama and run:
     ```bash
     ollama ps
     ```
   * Check that the model loads onto the GPU rather than falling back to CPU-only execution.
   * Confirm the eGPU is selected (example verified working 09 Dec 2026):
     ```bash
     journalctl -u ollama -n 200 --no-pager | grep -i -E 'vulkan.*device|physical|amd|nvidia|intel|9060'
     # verified output:
     # llama_prepare_model_devices: using device Vulkan0 (AMD Radeon RX 9060 XT (RADV GFX1200)) (0000:09:00.0) - 16319 MiB free
     ```
   * `ollama ps` should show `100% GPU` (e.g. `llama3.1:8b 9.2 GB 100% GPU`), and `rocm-smi` VRAM% should climb while the model is loaded (e.g. `41% -> 54%`). `rocm-smi` GPU% only spikes during generation — 0% when idle is normal.

---

## Recommended Models for Green Man's Assistant Types

Tested target: **RX 9060 XT 16GB eGPU + 32GB RAM**. Stay in the **7B–14B (Q4)** range so models fit fully in VRAM (~7–10GB each). A 30B+ model will spill to CPU and run slow over Thunderbolt 3.

> Install note: use the official Ollama install (`curl -fsSL https://ollama.com/install.sh | sh`), not Snap — Snap does not create `ollama.service` and its confinement blocks ROCm (`/dev/kfd` / `/dev/dri`). Change the model store drive with `OLLAMA_MODELS`, e.g. `sudo systemctl edit ollama` → `Environment="OLLAMA_MODELS=/mnt/data/ollama/models"`.

### 1. Questions only — general Q&A, no tools
Best for: fast, smart, strict instruction-following with no file / shell access.
* **Primary:** `gemma3:12b` — best instruction-follower in this VRAM class, strong general knowledge
  ```bash
  ollama pull gemma3:12b
  ```
* **Alternative for deeper reasoning:** `qwen3:14b` or `deepseek-r1:14b` (slower, thinks step-by-step — best for intelligence tests)
  ```bash
  ollama pull qwen3:14b
  ollama pull deepseek-r1:14b
  ```

### 2. Screenshot — see and explain the screen
Best for: vision models that can read screenshots, errors, diagrams, Unity Editor windows.
* **Primary:** `qwen2.5vl:7b` — best small vision model for screenshots / docs / UI
  ```bash
  ollama pull qwen2.5vl:7b
  ```
* **Alternative:** `gemma3:12b` (also has vision, better instructions) or `llama3.2-vision:11b`
  ```bash
  ollama pull llama3.2-vision:11b
  ```
* Tip: Ollama takes images, not `.mp4` directly — extract frames with `ffmpeg` or use Open WebUI for multi-image chat.

### 3. Desktop control — see + act precisely
Best for: plan with text, ground with vision. Requires vision + strict step-following; keep temperature low.
* **Primary pair:** `qwen2.5vl:7b` (to see) + `gemma3:12b` (to plan steps)
* **Why:** No 14B local model reliably does pixel-perfect GUI grounding alone. Let the VL model describe coordinates / controls, let the instruct model emit one strict step at a time and wait for a new screenshot to verify.
* Prompt pattern: `Return ONLY: Action: <click|type|scroll> | Target: <...> | Value: <...> | Verify: <what screenshot should show next>`

### 4. Workspace files — Unity / VS Code projects
Best for: C#, Unity APIs, refactors across files, long context.
* **Primary:** `qwen2.5-coder:14b` — best 16GB-fit Unity/C#/Python coder, works with Continue / Cline in VS Code
  ```bash
  ollama pull qwen2.5-coder:14b
  ```
* **Alternative for explanation:** `phi4:14b` or `qwen3:14b`
  ```bash
  ollama pull phi4:14b
  ```

### 5. Run command — shell / terminal commands
Best for: bash, `systemctl`, `rocm-smi`, `ffmpeg`, git — where a bad command hurts.
* **Primary:** `qwen2.5-coder:14b` — strongest shell + scripting in this size
* **For planning risky sequences:** `deepseek-r1:14b` or `qwen3:14b`, then review before running
* Safety pattern: ask for an explanation plus one bash block, no `sudo rm -rf`, wait for confirm, and test with `ollama ps` / `journalctl -u ollama` after changes.

### Quick start set (pull in this order)
```bash
ollama pull gemma3:12b
ollama pull qwen2.5-coder:14b
ollama pull qwen2.5vl:7b
ollama pull qwen3:14b
```
Covers all five Green Man types in ~30GB. Add `deepseek-r1:14b` and `phi4:14b` only if you have drive space (see `OLLAMA_MODELS` above).

**Image / video generation note:** Ollama image generation (`x/z-image-turbo`, `x/flux2-klein`) is [macOS-only experimental as of Jan 2026, Linux coming soon](https://ollama.com/blog/image-generation). For images on this Linux + AMD box use ComfyUI / Fooocus + SDXL/Flux; for video use ComfyUI + LTX-Video or cloud — not Ollama.

---

## Quick Troubleshooting Checklist
* **Port check:** Confirm you are plugged into the dedicated **Thunderbolt 3** port on the Alienware 17 R4 rather than a standard USB-C data port.
* **Power check:** Make sure the external PCIe power connector(s) on the RX 9060 XT are fully clicked in and the Sonnet 750ex power switch is on.
* **Service restart:** Whenever you change environment variables or reconnect the eGPU while Ollama is running, restart Ollama so it re-queries available compute devices.

### `No files found for ollama.service` on `sudo systemctl edit ollama`
**Cause:** Ollama was installed from Snap (`/snap/bin/ollama`), which does not create `ollama.service`. Step 4 assumes the official install.

**Diagnose:**
```bash
which ollama
ollama --version
systemctl status ollama
ls /etc/systemd/system/ollama* /lib/systemd/system/ollama* 2>&1
```
If `which ollama` = `/snap/bin/ollama` and `systemctl status ollama` = `could not be found`, this is the issue. Do NOT run `systemctl edit --force --full` — it creates an empty service.

**Fix — replace Snap with official Ollama (recommended for ROCm/eGPU, Snap blocks `/dev/kfd` / `/dev/dri`):**
```bash
sudo snap remove ollama
curl -fsSL https://ollama.com/install.sh | sh
systemctl status ollama
```
Then `sudo systemctl edit ollama` will work. Official binary lives at `/usr/local/bin/ollama` (not `/usr/bin/ollama` — that missing path is normal).

### `bash: /snap/bin/ollama: No such file or directory` after removing Snap
**Cause:** `bash` cached the old Snap path.

**Fix:**
```bash
hash -r
which ollama  # should now show /usr/local/bin/ollama
ollama pull qwen2.5:14b
```
If `which ollama` shows nothing, install the official version first (see above). Close/reopen the terminal if the error persists.

---

## Contributing

Contributions are welcome. Please open a pull request with a clear explanation of the change and its purpose.

---

## Help Me Help You

This project is independently built and maintained, and developing it takes time—especially testing integrations and keeping it reliable across Linux setups. Your support helps me continue improving the project, fixing issues, and keeping it free and local-first. If this project is useful to you, a contribution is greatly appreciated.


<a href="https://www.buymeacoffee.com/bryanspms" target="_blank">
  <img src= "BuyMeAcoffee-qrCode.png" alt="Buy Me A Coffee" width="180">
</a>
&nbsp;&nbsp;
<a href="https://www.buymeacoffee.com/bryanspms" target="_blank">
  <img src= "BuyMeAcoffee.gif" alt="Buy Me A Coffee" width="180">
</a>

---

## License

Alienware-17-R4-GPU-Upgrade is licensed under the [MIT License](LICENSE). Copyright (c) 2026
Bryan Price. See the license file for the full terms.

---

## Attribution

If you build upon this project, attribution is appreciated:

> Based on Alienware-17-R4-GPU-Upgrade (https://github.com/bryanspms/Alienware-17-R4-GPU-Upgrade) by Bryan Price