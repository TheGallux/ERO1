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

# Choose `fD`, `fW` and `fp`
echo " === Parameters selection ==="

echo "Usuals scenarios:"
echo "    - Cost minimization[1]"
echo "    - Balanced[2]"
echo "    - Critical services focused[3]"
echo "    - Other[4]"

choice=-1
if [ $choice -lt 1 ] || [ $choice -gt 4 ]; then
    printf "Choice: "
    read -r choice
fi

case "$choice" in
    1)
        fD=0.2; fW=0.2; fp=0.6
        ;;
    2)
        fD=0.3; fW=0.5; fp=0.2
        ;;
    3)
        fD=0.2; fW=0.6; fp=0.2
        ;;
    4)
        printf "Enter fD value: "
        read -r fD

        printf "Enter fW value: "
        read -r fW

        printf "Enter fp value: "
        read -r fp
        ;;
    *)
        echo "Invalid choice."
        exit 1
        ;;
esac

echo
echo "Selected parameters:"
echo "    - fD = $fD"
echo "    - fW = $fW"
echo "    - fp = $fp"
echo

echo

# Launch the code
echo " === Launching the code ==="
(
    cd src || exit 1
    python main.py -fD "$fD" -fW "$fW" -fp "$fp"
)
