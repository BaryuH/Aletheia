"""CocoGlide external test set, with paired COCO originals and GLIDE edits."""

from ._staging import FolderDataset


class CocoGlideDataset(FolderDataset):
    name = "cocoglide"
    authentic_folder = "authentic"
    manipulated_folder = "manipulated"
