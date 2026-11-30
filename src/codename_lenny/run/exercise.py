class Exercise:
    def __init__(
        self,
        instructions: str = "",
        resources:    list[str] | None = None,
        test:         list[str] | None = None,
    ) -> None:
        self.instructions = instructions
        self.resources = [] if resources is None else resources
        self.test = [] if test is None else test
