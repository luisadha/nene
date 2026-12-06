#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

__version__ = "1.7.0"


def center_text(text):
  width = shutil.get_terminal_size((80, 20)).columns
  return text.center(width)


def logo():
  text = "[ !echo <(!True) ]"

  # coba baca lebar terminal via tput (tetap berfungsi lewat pipe)
  try:
    width = int(subprocess.check_output(["tput", "cols"]).decode().strip())
  except Exception:
    width = shutil.get_terminal_size((80, 20)).columns

  padding = (width - len(text) - 2) // 2
  padding = max(padding, 0)
  banner = "=" * padding + " " + text + " " + "=" * padding
  if len(banner) < width:
    banner += "="
  print(banner)


def banner():
  print("\n")
  logo()
  print("\n" + center_text("Try online apps from luisadha using Curl") + "\n")
  print("=" * shutil.get_terminal_size((80, 20)).columns)
  print(f"Script: nene {__version__}")
  print("Author: luisadha")
  print("Source: https://github.com")


def fetch_info(item):
  """Mengambil type dan version dari <url>/info.json"""
  name, url, fallback_type = item
  info_url = f"{url.rstrip('/')}/info.json"

  app_type = fallback_type
  version = "-"

  try:
    req = urllib.request.Request(
        info_url, headers={"User-Agent": f"nene/{__version__}"}
    )
    with urllib.request.urlopen(req, timeout=3) as resp:
      if resp.status == 200:
        data = json.loads(resp.read().decode("utf-8"))
        # Mendukung format string maupun list untuk 'type'
        raw_type = data.get("type", app_type)
        if isinstance(raw_type, list):
          app_type = "/".join(raw_type)
        else:
          app_type = str(raw_type)

        version = str(data.get("version", "-"))
  except Exception:
    # Jika info.json belum ada atau offline, tetap pakai nilai fallback
    pass

  return (name, url, app_type, version)


# Ambil apps dari update-lists
raw_items = []
pkg_file = os.path.join(os.environ["HOME"], ".local/share/nene/update-lists")

if os.path.isfile(pkg_file):
  with open(pkg_file, "r", encoding="utf-8") as f:
    for line in f:
      line = line.strip()
      if not line or line.startswith("#"):
        continue
      parts = line.split(maxsplit=2)
      if len(parts) == 3:
        name, url, fallback_type = parts
      elif len(parts) == 2:
        name, url = parts
        fallback_type = "unknown"
      elif len(parts) == 1:
        name = parts[0]
        url = f"https://luisadha.github.io/{name.lower()}"  # default URL
        fallback_type = "unknown"
      else:
        continue
      raw_items.append((name, url, fallback_type))
else:
  print(f"No package file found at {pkg_file}")

# Ambil metadata info.json secara paralel agar cepat
apps = []
if raw_items:
  print("Fetching metadata...", end="\r", flush=True)
  with ThreadPoolExecutor(max_workers=10) as executor:
    fetched = list(executor.map(fetch_info, raw_items))
  # Sortir berdasarkan nama
  apps = sorted(fetched, key=lambda x: x[0])

# === Menu utama ===
while True:
  banner()

  if not apps:
    print(
        "No data apps found.\nTry `nene -u` to solve this issue.", flush=True
    )
    break

  # Hitung lebar dinamis tiap kolom agar sejajar rapi
  col_name_w = max(
      max(len(f"{i}) {name}") for i, (name, _, _, _) in enumerate(apps, start=1)),
      len("0) EXIT"),
  )
  col_type_w = max(
      max(len(app_type) for _, _, app_type, _ in apps), len("Type")
  )
  col_ver_w = max(max(len(ver) for _, _, _, ver in apps), len("Version"))

  # Header tabel
  header = f"{'Applications':<{col_name_w}} | {'Type':<{col_type_w}} | {'Version':<{col_ver_w}}"
  print(header)
  print("-" * len(header))

  # Tampilkan menu
  for i, (name, _, app_type, version) in enumerate(apps, start=1):
    label_name = f"{i}) {name}"
    print(
        f"{label_name:<{col_name_w}} | {app_type:<{col_type_w}} |"
        f" {version:<{col_ver_w}}"
    )

  # EXIT
  print("-" * len(header))
  print(f"{'0) EXIT':<{col_name_w}}")

  # Input user
  try:
    choice = input("\nSelect an option: ").strip()
    if not choice.isdigit():
      continue
    choice = int(choice)
  except (EOFError, KeyboardInterrupt):
    print("\nExiting..")
    sys.exit(0)

  if choice == 0:
    print("You selected (0)\nExiting..")
    break
  elif 1 <= choice <= len(apps):
    name, url, _, _ = apps[choice - 1]
    print(f"You selected ({choice}): {name}\nLaunching..")
    time.sleep(1)
    os.system(f'bash -c "source <(curl -sSL {url})"')
  else:
    print("Invalid option.\n")
