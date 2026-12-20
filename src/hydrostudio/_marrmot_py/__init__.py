"""Native Python port of the MARRMoT v2.1.1 hydrological modeling toolbox.

Original MATLAB/Octave code: Copyright (C) 2019, 2021 Wouter J.M. Knoben, Luca Trotter.
Licensed under GNU GPL v3. See src/hydrostudio/_vendor/marrmot/LICENSE.
"""
from .base import MARRMoTModel, newton_raphson
from .models import MODEL_CLASSES, get_marrmot_class

__all__ = ["MARRMoTModel", "MODEL_CLASSES", "get_marrmot_class", "newton_raphson"]
