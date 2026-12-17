"""Columbia Uncompressed Image Splicing Detection Evaluation Dataset."""

from ._staging import FolderDataset


class ColumbiaDataset(FolderDataset):
    name = "columbia"
    authentic_folder = "4cam_auth"
    manipulated_folder = "4cam_splc"
