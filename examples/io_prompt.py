import enum

import yuio.io


class Dish(enum.Enum):
    FISH = "fish"
    MEAT = "meat"
    VEGAN_BURGER = "vegan burger"


if __name__ == "__main__":
    dish = yuio.io.ask[Dish](
        "What would you like for dinner?",
        default_interactive=Dish.VEGAN_BURGER,
        default=Dish.VEGAN_BURGER,
    )
    with_fries = yuio.io.ask[bool](
        "Maybe add some fries?", default_interactive=True, default=True
    )

    description = dish.value
    if with_fries:
        description += " with fries"

    yuio.io.success("Alright, %s it is!", description)
