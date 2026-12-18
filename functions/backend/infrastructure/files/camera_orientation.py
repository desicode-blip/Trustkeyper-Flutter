"""Python port of camera-orientation.js; callable/data contracts preserved."""

from backend.shared.compat import *


def cameraOrientation(bytes=UNDEFINED, *_extra):
    if truth(
        (
            _v2
            if truth(
                _v2 := (
                    _v1
                    if truth(_v1 := binary("<", get(bytes, "length", False), 4))
                    else binary("!==", get(bytes, 0, False), 255)
                )
            )
            else binary("!==", get(bytes, 1, False), 216)
        )
    ):
        return 1
    cursor = 2
    segment = 0
    while truth(
        (
            binary("<=", binary("+", cursor, 4), get(bytes, "length", False))
            if truth(_v3 := binary("<", segment, 65536))
            else _v3
        )
    ):
        if truth(
            binary(
                "!==",
                get(
                    bytes,
                    update_local(cursor, (cursor := binary("+", cursor, 1))),
                    False,
                ),
                255,
            )
        ):
            return 1
        while truth(binary("===", get(bytes, cursor, False), 255)):
            update_local(cursor, (cursor := binary("+", cursor, 1)))
        marker = get(
            bytes, update_local(cursor, (cursor := binary("+", cursor, 1))), False
        )
        if truth(
            (
                _v4
                if truth(_v4 := binary("===", marker, 218))
                else binary("===", marker, 217)
            )
        ):
            return 1
        if truth(
            (
                _v6
                if truth(_v6 := binary("===", marker, 1))
                else (
                    binary("<=", marker, 216)
                    if truth(_v5 := binary(">=", marker, 208))
                    else _v5
                )
            )
        ):
            continue
        if truth(binary(">", binary("+", cursor, 2), get(bytes, "length", False))):
            return 1
        length = call(get(bytes, "readUInt16BE", False), cursor)
        end = binary("+", cursor, length)
        if truth(
            (
                _v7
                if truth(_v7 := binary("<", length, 2))
                else binary(">", end, get(bytes, "length", False))
            )
        ):
            return 1
        if truth(
            (
                call(
                    get(
                        call(
                            get(bytes, "subarray", False),
                            binary("+", cursor, 2),
                            binary("+", cursor, 8),
                        ),
                        "equals",
                        False,
                    ),
                    call(get(Buffer, "from", False), "Exif\u0000\u0000"),
                )
                if truth(
                    _v9 := (
                        binary(">=", length, 16)
                        if truth(_v8 := binary("===", marker, 225))
                        else _v8
                    )
                )
                else _v9
            )
        ):
            tiff = call(get(bytes, "subarray", False), binary("+", cursor, 8), end)
            order = call(
                get(call(get(tiff, "subarray", False), 0, 2), "toString", False),
                "ascii",
            )
            if truth(
                unary("!", call(get(array(["II", "MM"]), "includes", False), order))
            ):
                return 1

            def _fn10(offset=UNDEFINED, *_extra):
                return (
                    call(get(tiff, "readUInt16LE", False), offset)
                    if truth(binary("===", order, "II"))
                    else call(get(tiff, "readUInt16BE", False), offset)
                )
                return UNDEFINED

            short = _fn10

            def _fn11(offset=UNDEFINED, *_extra):
                return (
                    call(get(tiff, "readUInt32LE", False), offset)
                    if truth(binary("===", order, "II"))
                    else call(get(tiff, "readUInt32BE", False), offset)
                )
                return UNDEFINED

            long = _fn11
            if truth(binary("!==", call(short, 2), 42)):
                return 1
            directory = call(long, 4)
            if truth(
                (
                    _v12
                    if truth(_v12 := binary("<", directory, 8))
                    else binary(
                        ">", binary("+", directory, 2), get(tiff, "length", False)
                    )
                )
            ):
                return 1
            count = call(short, directory)
            if truth(
                binary(
                    ">",
                    binary("+", binary("+", directory, 2), binary("*", count, 12)),
                    get(tiff, "length", False),
                )
            ):
                return 1
            entry = 0
            while truth(binary("<", entry, count)):
                offset = binary("+", binary("+", directory, 2), binary("*", entry, 12))
                if truth(
                    (
                        binary("===", call(long, binary("+", offset, 4)), 1)
                        if truth(
                            _v14 := (
                                binary("===", call(short, binary("+", offset, 2)), 3)
                                if truth(
                                    _v13 := binary("===", call(short, offset), 274)
                                )
                                else _v13
                            )
                        )
                        else _v14
                    )
                ):
                    value = call(short, binary("+", offset, 8))
                    return (
                        value
                        if truth(
                            (
                                binary("<=", value, 8)
                                if truth(_v15 := binary(">=", value, 1))
                                else _v15
                            )
                        )
                        else 1
                    )
                update_local(entry, (entry := binary("+", entry, 1)))
        (cursor := end)
        update_local(segment, (segment := binary("+", segment, 1)))
    return 1
    return UNDEFINED


def cameraPageLayout(orientation=UNDEFINED, width=UNDEFINED, height=UNDEFINED, *_extra):
    matrices = obj(
        {1: array([1, 0, 0, 1, 0, 0])},
        {2: array([unary("-", 1), 0, 0, 1, width, 0])},
        {3: array([unary("-", 1), 0, 0, unary("-", 1), width, height])},
        {4: array([1, 0, 0, unary("-", 1), 0, height])},
        {5: array([0, unary("-", 1), unary("-", 1), 0, height, width])},
        {6: array([0, unary("-", 1), 1, 0, 0, width])},
        {7: array([0, 1, 1, 0, 0, 0])},
        {8: array([0, 1, unary("-", 1), 0, height, 0])},
    )
    swapped = (
        binary("<=", orientation, 8)
        if truth(_v16 := binary(">=", orientation, 5))
        else _v16
    )
    return obj(
        {"width": (height if truth(swapped) else width)},
        {"height": (width if truth(swapped) else height)},
        {
            "matrix": (
                get(matrices, 1, False)
                if nullish(_v17 := get(matrices, orientation, False))
                else _v17
            )
        },
    )
    return UNDEFINED
