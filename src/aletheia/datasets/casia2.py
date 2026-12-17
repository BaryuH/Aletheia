"""CASIA v2.0 staged from the Au and Tp release folders."""

from ._staging import FolderDataset


class Casia2Dataset(FolderDataset):
    name = "casia2"
    authentic_folder = "Au"
    manipulated_folder = "Tp"
