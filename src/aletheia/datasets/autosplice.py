"""AutoSplice or CocoGlide staged as a single image-level benchmark split."""

from ._staging import FolderDataset


class AutoSpliceDataset(FolderDataset):
    name = "autosplice"
    authentic_folder = "authentic"
    manipulated_folder = "manipulated"
