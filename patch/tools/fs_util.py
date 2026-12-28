import os
# в check_output_dir заменить построение roots на:
    roots = [Path(os.path.expandvars(a)).expanduser().resolve() for a in allowed]