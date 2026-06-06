#!/bin/sh

# Launch the environment
if ! [ -d venv ]; then
    echo " === Initializaing the environment ==="

    python3 -m venv venv
    . venv/bin/activate
    pip install -r requirements.txt
else
    echo " === Environment already initialized ==="
    . venv/bin/activate
fi

echo

# Launch the code
echo " === Launching the code ==="
cd src && python main.py -fD 0.3 -fW 0.5 -fp 0.2; cd ..
