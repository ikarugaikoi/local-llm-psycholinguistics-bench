def read_image(path):
    raise NotImplementedError("read_image")


def write_image(path, raw, pixdim, affine, *, endian="<", slope=1., inter=0.):
    raise NotImplementedError("write_image")


def voxel_to_world(affine, points):
    raise NotImplementedError("voxel_to_world")


def world_to_voxel(affine, points):
    raise NotImplementedError("world_to_voxel")
