import sys
import numpy as np
from PIL import Image


class RealESRGANEnhancer:
    def __init__(self):
        # BasicSR versions may import the removed torchvision.transforms.functional_tensor
        # module. Alias the supported functional module before importing Real-ESRGAN.
        import torch
        import torchvision.transforms.functional as tv_functional
        sys.modules.setdefault("torchvision.transforms.functional_tensor", tv_functional)

        from basicsr.archs.rrdbnet_arch import RRDBNet
        from realesrgan import RealESRGANer

        # Intel Mac: MPS is unavailable, so PyTorch uses CPU.
        mps = getattr(torch.backends, "mps", None)
        self.device = torch.device("mps" if mps and mps.is_available() else "cpu")
        model = RRDBNet(
            num_in_ch=3, num_out_ch=3, num_feat=64, num_block=23,
            num_grow_ch=32, scale=4
        )
        self.upsampler = RealESRGANer(
            scale=4,
            model_path="https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth",
            model=model, tile=256, tile_pad=10, pre_pad=0,
            half=False, device=self.device
        )

    def enhance(self, frame_path, output_path):
        with Image.open(frame_path) as image:
            array = np.asarray(image.convert("RGB"))
        enhanced, _ = self.upsampler.enhance(array, outscale=4)
        Image.fromarray(enhanced).save(output_path, format="PNG")
