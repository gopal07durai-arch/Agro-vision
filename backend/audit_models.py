"""
audit_models.py
-----------------
Audits all existing Keras model files: input shape, output shape, parameter count.
"""
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import tensorflow as tf
from pathlib import Path

sub_dir = Path(r'c:\Users\gopal\OneDrive\Desktop\trail 2\backend\model\sub_models')

# Check crop classifier
cc_path = sub_dir / 'crop_classifier.keras'
print('=== CROP CLASSIFIER ===')
if cc_path.exists():
    m = tf.keras.models.load_model(str(cc_path), compile=False)
    print(f'  Input shape:  {m.input_shape}')
    print(f'  Output shape: {m.output_shape}')
    print(f'  Total params: {m.count_params():,}')
else:
    print('  MISSING')

# Check each disease model
models_info = {
    'blackgram':  {'size': 224, 'expected_classes': 5},
    'cotton':     {'size': 224, 'expected_classes': 6},
    'eggplant':   {'size': 224, 'expected_classes': 7},
    'groundnut':  {'size': 150, 'expected_classes': 6},
    'paddy':      {'size': 224, 'expected_classes': 6},
    'sugarcane':  {'size': 224, 'expected_classes': 3},
    'sunflower':  {'size': 224, 'expected_classes': 13},
    'tomato':     {'size': 150, 'expected_classes': 10},
    'turmeric':   {'size': 224, 'expected_classes': 4},
    'wheat':      {'size': 224, 'expected_classes': 4},
}

print('\n=== DISEASE MODELS ===')
for name, info in models_info.items():
    p = sub_dir / f'{name}.keras'
    if p.exists():
        try:
            m = tf.keras.models.load_model(str(p), compile=False)
            actual_out = m.output_shape[-1]
            expected = info['expected_classes']
            status = 'OK' if actual_out == expected else f'MISMATCH expected={expected} got={actual_out}'
            size_mb = p.stat().st_size // (1024 * 1024)
            print(f'  [{name}] {size_mb}MB | in={m.input_shape} | out={m.output_shape} | {status}')
        except Exception as e:
            print(f'  [{name}] ERROR loading: {e}')
    else:
        print(f'  [{name}] MISSING')

print('\nAudit complete.')
