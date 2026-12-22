"""Decoding of NFSv4 GETATTR replies (XDR attribute values)."""
import struct


class _XDRReader:
    """Reads XDR (RFC 4506) items from a GETATTR reply, in order."""

    def __init__(self, data):
        self._data = data
        self.offset = 0

    def _take(self, size):
        end = self.offset + size
        if end > len(self._data):
            raise ValueError('truncated')
        chunk = self._data[self.offset:end]
        self.offset = end
        return chunk

    def uint32(self):
        return struct.unpack('>I', self._take(4))[0]

    def int32(self):
        return struct.unpack('>i', self._take(4))[0]

    def uint64(self):
        return struct.unpack('>Q', self._take(8))[0]

    def int64(self):
        return struct.unpack('>q', self._take(8))[0]

    def bool(self):
        value = self.uint32()
        if value > 1:
            raise ValueError('invalid bool %d' % value)
        return value == 1

    def opaque(self):
        data = self._take(self.uint32())
        self._take(-len(data) % 4)          # padding to a 4-byte boundary
        return data

    def string(self):
        return self.opaque().decode('utf-8', 'surrogateescape')

    def array(self, item):
        return [item(self) for _ in range(self.uint32())]

    def optional(self, item):
        """An XDR array of at most one item (<1>): the item or None."""
        items = self.array(item)
        if len(items) > 1:
            raise ValueError('%d items in an optional value' % len(items))
        return items[0] if items else None


# Composite XDR types, decoded to tuples in field order
_u32, _i32 = _XDRReader.uint32, _XDRReader.int32
_u64, _i64 = _XDRReader.uint64, _XDRReader.int64
_bool, _opaque, _str = _XDRReader.bool, _XDRReader.opaque, _XDRReader.string

def _bitmap4(reader):           # a tuple of words, like returned_bitmap
    return tuple(reader.array(_u32))

def _nfstime4(reader):          # (seconds, nseconds)
    return (reader.int64(), reader.uint32())

def _settime4(reader):          # (how, time); time is None for server time
    how = reader.uint32()
    return (how, _nfstime4(reader) if how == 1 else None)

def _pair(item):                # fsid4, specdata4, change_policy4, ...
    return lambda reader: (item(reader), item(reader))

def _nfsace4(reader):           # (type, flag, access_mask, who)
    return (reader.uint32(), reader.uint32(), reader.uint32(), reader.string())

def _nfsacl41(reader):          # (flag, [nfsace4])
    return (reader.uint32(), reader.array(_nfsace4))

def _pathname4(reader):         # [component]
    return reader.array(_str)

def _fs_locations4(reader):     # (fs_root, [([server], rootpath)])
    return (_pathname4(reader),
            reader.array(lambda reader: (reader.array(_str), _pathname4(reader))))

def _fs4_status(reader):        # (absent, type, source, current, age, version)
    return (reader.bool(), reader.uint32(), reader.string(), reader.string(), reader.int32(),
            _nfstime4(reader))

def _fs_locations_info4(reader):
    # (flags, valid_for, fs_root,
    #  [([(currency, info, server)], rootpath)])
    server = lambda reader: (reader.int32(), reader.opaque(), reader.string())
    item = lambda reader: (reader.array(server), _pathname4(reader))
    return (reader.uint32(), reader.int32(), _pathname4(reader), reader.array(item))

def _mdsthreshold4(reader):     # [(layout_type, hintset, hintlist)]
    return reader.array(lambda reader: (reader.uint32(), _bitmap4(reader), reader.opaque()))

def _posixace4(reader):         # (tag, perm, who)
    return (reader.uint32(), reader.uint32(), reader.string())


# Attribute XDR formats by ID: RFC 7530 (0–55), RFC 8881 (56–76),
# RFCs 7862 and 7863 (77–80), RFC 8275 (81), RFC 8276 (82),
# RFC 9754 (83–86), and draft-ietf-nfsv4-posix-acls (89–92).
_ATTR_DECODERS = {
    0: _bitmap4,                # supported_attrs
    1: _u32,                    # type
    2: _u32,                    # fh_expire_type
    3: _u64,                    # change
    4: _u64,                    # size
    5: _bool,                   # link_support
    6: _bool,                   # symlink_support
    7: _bool,                   # named_attr
    8: _pair(_u64),             # fsid: (major, minor)
    9: _bool,                   # unique_handles
    10: _u32,                   # lease_time, in seconds
    11: _u32,                   # rdattr_error
    12: lambda reader: reader.array(_nfsace4),    # acl
    13: _u32,                   # aclsupport
    14: _bool,                  # archive
    15: _bool,                  # cansettime
    16: _bool,                  # case_insensitive
    17: _bool,                  # case_preserving
    18: _bool,                  # chown_restricted
    19: _opaque,                # filehandle
    20: _u64,                   # fileid
    21: _u64,                   # files_avail
    22: _u64,                   # files_free
    23: _u64,                   # files_total
    24: _fs_locations4,         # fs_locations
    25: _bool,                  # hidden
    26: _bool,                  # homogeneous
    27: _u64,                   # maxfilesize
    28: _u32,                   # maxlink
    29: _u32,                   # maxname
    30: _u64,                   # maxread
    31: _u64,                   # maxwrite
    32: _str,                   # mimetype
    33: _u32,                   # mode
    34: _bool,                  # no_trunc
    35: _u32,                   # numlinks
    36: _str,                   # owner
    37: _str,                   # owner_group
    38: _u64,                   # quota_avail_hard
    39: _u64,                   # quota_avail_soft
    40: _u64,                   # quota_used
    41: _pair(_u32),            # rawdev: (major, minor)
    42: _u64,                   # space_avail
    43: _u64,                   # space_free
    44: _u64,                   # space_total
    45: _u64,                   # space_used
    46: _bool,                  # system
    47: _nfstime4,              # time_access
    48: _settime4,              # time_access_set
    49: _nfstime4,              # time_backup
    50: _nfstime4,              # time_create
    51: _nfstime4,              # time_delta
    52: _nfstime4,              # time_metadata
    53: _nfstime4,              # time_modify
    54: _settime4,              # time_modify_set
    55: _u64,                   # mounted_on_fileid
    56: _nfstime4,              # dir_notif_delay
    57: _nfstime4,              # dirent_notif_delay
    58: _nfsacl41,              # dacl
    59: _nfsacl41,              # sacl
    60: _pair(_u64),            # change_policy: (major, minor)
    61: _fs4_status,            # fs_status
    62: lambda reader: reader.array(_u32),    # fs_layout_types
    63: lambda reader: (reader.uint32(), reader.opaque()),     # layout_hint: (type, body)
    64: lambda reader: reader.array(_u32),    # layout_types
    65: _u32,                   # layout_blksize
    66: _u32,                   # layout_alignment
    67: _fs_locations_info4,    # fs_locations_info
    68: _mdsthreshold4,         # mdsthreshold
    69: lambda reader: (reader.uint64(), reader.optional(_nfstime4)),  # retention_get
    70: lambda reader: (reader.bool(), reader.optional(_u64)),         # retention_set
    71: lambda reader: (reader.uint64(), reader.optional(_nfstime4)),  # retentevt_get
    72: lambda reader: (reader.bool(), reader.optional(_u64)),         # retentevt_set
    73: _u64,                   # retention_hold
    74: _pair(_u32),            # mode_set_masked: (value, mask)
    75: _bitmap4,               # suppattr_exclcreat
    76: _u32,                   # fs_charset_cap
    77: _u32,                   # clone_blksize
    78: _u64,                   # space_freed
    79: _u32,                   # change_attr_type
    80: lambda reader: (reader.uint32(), reader.uint32(), reader.opaque()),  # sec_label: (lfs, pi, data)
    # mode_umask is only meaningful when creating a file; Linux nfsd sets
    # its bit in GETATTR replies but sends no value, so it decodes to None.
    81: lambda reader: None,         # mode_umask
    82: _bool,                  # xattr_support
    83: _bool,                  # offline
    84: _nfstime4,              # time_deleg_access
    85: _nfstime4,              # time_deleg_modify
    86: lambda reader: tuple(_bitmap4(reader) for _ in range(5)),  # open_arguments
    89: _u32,                   # acl_trueform
    90: _u32,                   # acl_trueform_scope
    91: lambda reader: reader.array(_posixace4),  # posix_default_acl
    92: lambda reader: reader.array(_posixace4),  # posix_access_acl
}


def _decode_attrs(bitmap, raw_attrs):
    """Decode a GETATTR reply into {attribute number: value}.

    The values in raw_attrs follow the attributes set in bitmap, in
    ascending attribute order.
    """
    reader = _XDRReader(raw_attrs)
    decoded = {}
    for word, mask in enumerate(bitmap):
        for bit in range(32):
            if not mask & (1 << bit):
                continue
            attr = word * 32 + bit
            decoder = _ATTR_DECODERS.get(attr)
            if decoder is None:
                raise ValueError('cannot decode attribute %d; use raw=True'
                                 % attr)
            try:
                decoded[attr] = decoder(reader)
            except ValueError as e:
                raise ValueError('attribute %d in GETATTR reply: %s'
                                 % (attr, e)) from None
    if reader.offset != len(raw_attrs):
        raise ValueError('GETATTR reply has %d unexpected trailing bytes'
                         % (len(raw_attrs) - reader.offset))
    return decoded
