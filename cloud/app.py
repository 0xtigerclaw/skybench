"""Runs SkyBench on Modal: every run gets its own Linux desktop, so nobody's computer is needed.
  modal run cloud/app.py::check                       tests the desktop's mouse and keyboard. No AI, no keys
  modal run cloud/app.py::battle --agents turix,opensky --models a,b --seeds 1
Results and logs land in results/local/cloud/. The keys come from the Modal secret "skybench"."""
import io, json, os, subprocess, sys, tarfile
from datetime import datetime
from pathlib import Path
import modal

HERE = Path(__file__).resolve().parent.parent
TURIX = '9c54883977962754b68b5a0bb61ac8f0d35a48c6'   # branch multi-agent-linux
image = (
    modal.Image.from_registry('python:3.12-slim-trixie')   # Freefall and DeskDive need a Linux this new
    .apt_install('git', 'curl', 'gcc', 'libc6-dev', 'linux-libc-dev', 'chromium', 'xvfb', 'openbox', 'x11-utils', 'x11-xserver-utils', 'xdotool', 'wmctrl', 'xclip',
                 'scrot', 'xdg-utils', 'python3-tk', 'tk', 'fonts-liberation', 'fonts-dejavu-core')
    # The same versions the Mac runs used.
    .pip_install('anthropic==2.25.0', 'ddgs==9.16.1', 'langchain==1.7.1', 'langchain-anthropic==1.9.3',
                 'langchain-core==1.9.6', 'langchain-google-genai==4.6.1', 'langchain-ollama==1.2.0',
                 'langchain-openai==1.8.11', 'openai==3.76.1', 'oss2==2.19.1', 'pillow==13.0.0', 'PyAutoGUI==0.9.54',
                 'pydantic==2.14.4', 'pynput==1.8.2', 'pyperclip==1.11.0', 'python-dotenv==1.2.4', 'RapidFuzz==4.0.1')
    .run_commands(f'git clone -q https://github.com/TurixAI/TuriX-CUA.git /turix && git -C /turix checkout -q {TURIX}')
    .run_commands(
        # Each agent sits apart from the others, at one fixed version.
        'python -m venv /agents/opensky && /agents/opensky/bin/pip install -q '
        'git+https://github.com/Abhishek764/opensky@75002a00b4d245dcd97bd37e02e21ddf28975c2f',
        'python -m venv /agents/kalino && /agents/kalino/bin/pip install -q kalino==0.2.1',
        'mkdir -p /agents/freefall /agents/deskdive /tmp/dl && cd /tmp/dl'
        ' && curl -fsSLO https://github.com/walidboulanouar/freefall/releases/download/v0.3.1/Freefall-linux-x86_64.AppImage'
        ' && curl -fsSL -o f.sums https://github.com/walidboulanouar/freefall/releases/download/v0.3.1/SHA256SUMS'
        ' && sha256sum -c --ignore-missing f.sums && chmod +x Freefall-linux-x86_64.AppImage'
        ' && ./Freefall-linux-x86_64.AppImage --appimage-extract >/dev/null && mv squashfs-root/* /agents/freefall/'
        ' && curl -fsSLO https://github.com/lymvista/DeskDive/releases/download/v0.4.2/deskdive-x86_64-unknown-linux-gnu.tar.gz'
        ' && curl -fsSL -o d.sums https://github.com/lymvista/DeskDive/releases/download/v0.4.2/SHA256SUMS'
        ' && sha256sum -c --ignore-missing d.sums && tar xzf deskdive-x86_64-unknown-linux-gnu.tar.gz -C /agents/deskdive'
        ' && chmod -R a+rX /agents && rm -rf /tmp/dl',
    )
    .apt_install('libpipewire-0.3-0t64', 'dbus', 'at-spi2-core')
    # The two Python packages are optional for Opensky. It uses them to read buttons and fields by name.
    .apt_install('python3-dbus', 'python3-xlib', 'libnss3', 'libgtk-3-0t64', 'libsecret-1-0')
    .run_commands(
        'mkdir -p /agents/opensky-saadkamal /tmp/dl && cd /tmp/dl'
        ' && curl -fsSLO https://github.com/saadkamal/opensky/releases/download/v0.9.14/Opensky-0.9.14-linux-x64.tar.gz'
        ' && curl -fsSL -o o.sums https://github.com/saadkamal/opensky/releases/download/v0.9.14/SHA256SUMS'
        ' && sha256sum -c --ignore-missing o.sums && tar xzf Opensky-0.9.14-linux-x64.tar.gz --strip-components=1 -C /agents/opensky-saadkamal'
        ' && chmod -R a+rX /agents/opensky-saadkamal && rm -rf /tmp/dl')
)
HF = 'https://huggingface.co/{}/resolve/{}/{}'
MAGE, QWEN = ('ggml-org/Mage-VL-Cowork-GGUF', 'bd54c175044fb33eeb70fbb58242233c61f6a390'), ('unsloth/Qwen3.5-9B-GGUF', '3885219b6810b007914f3a7950a8d1b469d598a5')
FILES = [(MAGE, 'Mage-VL-Cowork-Q8_0.gguf'), (MAGE, 'mmproj-Mage-VL-Cowork-Q8_0.gguf'), (QWEN, 'Qwen3.5-9B-Q4_K_M.gguf'), (QWEN, 'mmproj-F16.gguf')]
# The small models, in the versions a laptop would use, with llama.cpp to run them on a graphics card.
small = (image.dockerfile_commands('COPY --from=ghcr.io/ggml-org/llama.cpp@sha256:c2a5213104868a3620e65d19d7610433783f59bdd08595425d9b7b3f47acf631 /app /llama', 'COPY --from=ghcr.io/ggml-org/llama.cpp@sha256:c2a5213104868a3620e65d19d7610433783f59bdd08595425d9b7b3f47acf631 /usr/local/cuda/lib64 /llama/cuda')
         .run_commands('mkdir -p /models && cd /models && ' + ' && '.join(f'curl -fsSLO {HF.format(*r, f)}' for r, f in FILES))
         # llama.cpp does not find the graphics card without this file.
         .run_commands('python -m venv /nccl && /nccl/bin/pip install -q nvidia-nccl-cu12==2.27.5 && find /nccl -name libnccl.so.2 -exec cp -L {} /llama/cuda/ \\; && test -s /llama/cuda/libnccl.so.2'))


def with_code(image):
    if not modal.is_local(): return image
    for name in ('skybench.py', 'bench.js'):
        image = image.add_local_file(HERE / name, f'/bench/{name}')
    for name in ('challenges', 'agents', 'cloud'):
        image = image.add_local_dir(HERE / name, f'/bench/{name}', ignore=['**/__pycache__/**', '**/.DS_Store'])
    return image


image, small = with_code(image), with_code(small)
app = modal.App('skybench', image=image)
CARD = os.environ.get('SMALL_GPU', 'L4')   # the graphics card for small models: L4 or A10
SIZE = dict(cpu=4, memory=8192, retries=0, max_containers=20, single_use_containers=True)   # a brand new machine for every run


def desktop(*command, seconds):
    Path('/out').mkdir(exist_ok=True)
    try:
        subprocess.run(['/bench/cloud/desktop.sh', *command], timeout=seconds)
    except subprocess.TimeoutExpired:
        Path('/out/stuck.txt').write_text(f'Stopped after {seconds} seconds\n')
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode='w:gz') as t:
        t.add('/out', '.')
    return data.getvalue()


@app.function(timeout=300, **SIZE)
def hands():
    return desktop('python', '/bench/cloud/hands.py', seconds=240)


@app.function(timeout=1000, secrets=[modal.Secret.from_name('skybench')], **SIZE)
def run(agent, model, seed, challenge='job-application'):
    return desktop('/bench/cloud/run.sh', agent, model, str(seed), challenge, seconds=900)


@app.function(timeout=1300, image=small, gpu=CARD, **SIZE)
def run_small(agent, model, seed, challenge):   # no keys: the model is on this machine
    return desktop('/bench/cloud/run.sh', agent, model, str(seed), challenge, seconds=1200)


def save(data, name):
    folder = HERE / 'results/local/cloud' / f'{datetime.now():%Y%m%d-%H%M%S}-{name}'
    folder.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(folder, filter='data')
    print('Saved', folder, flush=True)
    return folder


@app.function(timeout=300, **SIZE)
def probe(script):
    with open('/tmp/said.txt', 'w') as f:   # a file, because helpers left running would hold a pipe open
        subprocess.run(['/bench/cloud/desktop.sh', 'bash', '-c', script], stdout=f, stderr=f, timeout=280)
    return Path('/tmp/said.txt').read_text()


@app.function(timeout=300, image=small, gpu=CARD, **SIZE)
def probe_small(script):
    return probe.local(script)


@app.local_entrypoint()
def look(script: str, small_models: bool = False):
    print((probe_small if small_models else probe).remote(Path(script).read_text())[-30000:])


@app.local_entrypoint()
def check():
    save(hands.remote(), 'hands')


MONTH = 25          # dollars. Modal gives $30 of free use a month, and other projects share it
RUN = 0.08          # dollars for the longest possible run (1000 seconds), rounded up
SMALL = ('microsoft/Mage-VL-Cowork', 'microsoft/Mage-VL-Cowork-qwen-form', 'Qwen/Qwen3.5-9B')   # these need a graphics card: up to 0.45 a run


def within_budget(runs, small):
    """Stops before a batch that could take this month's Modal use past MONTH. Modal's figures can lag, so every
    batch also counts its own runs at the highest price."""
    out = subprocess.run([sys.executable, '-m', 'modal', 'billing', 'report', '--for', 'this month', '--json'],
                         capture_output=True, text=True)
    if out.returncode: sys.exit('Could not read the Modal use this month, so nothing was started.')
    most = runs * RUN + small * {'L4': 0.40, 'A10': 0.45}[CARD]
    used = sum(float(v) for row in json.loads(out.stdout) for k, v in row.items() if 'cost' in k.lower())
    print(f'Modal this month: ${used:.2f} used. This batch adds at most ${most:.2f}. Limit ${MONTH}.', flush=True)
    if used + most > MONTH: sys.exit('That could pass the limit, so nothing was started.')


@app.local_entrypoint()
def battle(agents: str = '', models: str = '', seeds: str = '1', each: int = 2, challenge: str = 'job-application', pairs: str = ''):
    """Runs every agent with every model on every seed, or only the pairs given as agent=model,agent=model. At most `each` runs of one model go at once, because the
    model service gets overloaded and that would spoil the times."""
    chosen = [p.split('=') for p in pairs.split(',')] if pairs else [(a, m) for m in models.split(',') for a in agents.split(',')]
    waiting = [(a, m, int(s)) for s in seeds.split(',') for a, m in chosen]
    small_ones = sum(m in SMALL for _, m, _ in waiting)
    within_budget(len(waiting) - small_ones, small_ones)
    going = []
    while waiting or going:
        for job in waiting[:]:
            if sum(j[1] == job[1] for j, _ in going) < each:
                going.append((job, (run_small if job[1] in SMALL else run).spawn(*job, challenge))); waiting.remove(job)
        for item in going[:]:   # saves each run as soon as it ends
            (a, m, s), call = item
            name = f'{a}-{m.split("/")[-1]}-{s}'
            try: data = call.get(timeout=1)
            except TimeoutError: continue
            except Exception as e: print('FAILED', name, repr(e)[:300], flush=True)
            else: save(data, name)
            going.remove(item)
