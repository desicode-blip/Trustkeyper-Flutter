"""Python port of move-in-plan.js; callable/data contracts preserved."""

from backend.shared.compat import *


def moveInPlan(agreement=UNDEFINED, configuration=UNDEFINED, *_extra):
    fromType = chain_end(
        get(
            call(
                get(
                    call(
                        String,
                        (
                            ""
                            if nullish(
                                _v1 := chain_end(
                                    get(
                                        get(agreement, "propertyDetails", False),
                                        "rooms",
                                        True,
                                    )
                                )
                            )
                            else _v1
                        ),
                    ),
                    "match",
                    False,
                ),
                Regex("^([1-4](?:\\.5)?)\\+? BHK$", ""),
            ),
            1,
            True,
        )
    )
    bedrooms = (
        (
            call(get(Math, "ceil", False), call(Number, fromType))
            if truth(fromType)
            else (
                0
                if truth(
                    binary(
                        "===",
                        chain_end(
                            get(get(agreement, "propertyDetails", False), "rooms", True)
                        ),
                        "1 RK",
                    )
                )
                else None
            )
        )
        if nullish(_v2 := chain_end(get(configuration, "bedrooms", True)))
        else _v2
    )
    if truth(
        (
            _v4
            if truth(
                _v4 := (
                    _v3
                    if truth(
                        _v3 := unary(
                            "!", call(get(Number, "isInteger", False), bedrooms)
                        )
                    )
                    else binary("<", bedrooms, 0)
                )
            )
            else binary(">", bedrooms, 9)
        )
    ):
        return array([])
    washrooms = (
        call(get(Math, "max", False), 1, bedrooms)
        if nullish(_v5 := chain_end(get(configuration, "washrooms", True)))
        else _v5
    )

    def _fn6(_=UNDEFINED, index=UNDEFINED, *_extra):
        return array(
            [
                ("Bedroom " + string(binary("+", index, 1)) + ""),
                array(
                    [
                        "Room overview",
                        "Door and lock",
                        "Walls",
                        "Ceiling",
                        "Floor",
                        "Window",
                        "Lights and switches",
                        "Wardrobe",
                        Spread(
                            (
                                array(["Fan"])
                                if truth(binary("===", index, 0))
                                else array([])
                            )
                        ),
                    ]
                ),
            ]
        )
        return UNDEFINED

    def _fn7(_=UNDEFINED, index=UNDEFINED, *_extra):
        return array(
            [
                ("Washroom " + string(binary("+", index, 1)) + ""),
                array(
                    [
                        "Room overview",
                        "Door and lock",
                        "Walls and floor",
                        "Wash basin",
                        "Taps and shower",
                        "Toilet",
                        "Drain and pipes",
                        Spread(
                            (
                                array(["Geyser"])
                                if truth(binary("===", index, 0))
                                else array([])
                            )
                        ),
                    ]
                ),
            ]
        )
        return UNDEFINED

    definitions = array(
        [
            array(
                [
                    "Living room",
                    array(
                        [
                            "Entrance door",
                            "Door lock",
                            "Walls",
                            "Ceiling",
                            "Floor",
                            "Windows",
                            "Lights",
                            "Switches",
                            "Fans",
                            "Living room overview",
                        ]
                    ),
                ]
            ),
            array(
                [
                    "Kitchen",
                    array(
                        [
                            "Kitchen overview",
                            "Walls",
                            "Floor",
                            "Countertop",
                            "Sink",
                            "Sink tap",
                            "Under-sink pipes",
                            "Cabinets",
                            "Chimney",
                            "Stove area",
                            "Window",
                            "Sockets",
                        ]
                    ),
                ]
            ),
            Spread(call(get(Array, "from", False), obj({"length": bedrooms}), _fn6)),
            Spread(call(get(Array, "from", False), obj({"length": washrooms}), _fn7)),
            Spread(
                (
                    array([])
                    if truth(
                        binary(
                            "===", chain_end(get(configuration, "balcony", True)), False
                        )
                    )
                    else array(
                        [
                            array(
                                [
                                    "Balcony / utility",
                                    array(["Overview", "Floor", "Railing", "Drain"]),
                                ]
                            )
                        ]
                    )
                )
            ),
            array(
                [
                    "Fixtures & fittings",
                    array(
                        [
                            "Main locks",
                            "Intercom",
                            "Electrical panel",
                            "Water connections",
                            "Parking access",
                            "Other fixtures",
                        ]
                    ),
                ]
            ),
        ]
    )

    def _fn8(_arg9=UNDEFINED, roomIndex=UNDEFINED, *_extra):
        _v10 = _arg9
        room = get(_v10, 0)
        titles = get(_v10, 1)

        def _fn11(title=UNDEFINED, itemIndex=UNDEFINED, *_extra):
            return obj(
                {
                    "id": (
                        "room-" + string(roomIndex) + "-item-" + string(itemIndex) + ""
                    )
                },
                {"title": title},
                {
                    "optional": call(
                        get(
                            array(
                                [
                                    "Wardrobe",
                                    "Fan",
                                    "Fans",
                                    "Chimney",
                                    "Geyser",
                                    "Intercom",
                                    "Parking access",
                                    "Other fixtures",
                                    "Stove area",
                                ]
                            ),
                            "includes",
                            False,
                        ),
                        title,
                    )
                },
            )
            return UNDEFINED

        return obj({"room": room}, {"items": call(get(titles, "map", False), _fn11)})
        return UNDEFINED

    return call(get(definitions, "map", False), _fn8)
    return UNDEFINED
