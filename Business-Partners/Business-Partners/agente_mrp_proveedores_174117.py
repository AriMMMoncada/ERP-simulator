class Supplier:
    def __init__(self, name, lead_time, moq, preferred, active):
        self.name = name
        self.lead_time = lead_time
        self.moq = moq
        self.preferred = preferred
        self.active = active


def recommend_supplier(suppliers):
    activos = [s for s in suppliers if s.active]

    return sorted(
        activos,
        key=lambda s: (
            not s.preferred,
            s.lead_time
        )
    )[0]

supplier1 = Supplier("Proveedor A", 10, 100, False, True)
supplier2 = Supplier("Proveedor B", 5, 50, True, True)
supplier3 = Supplier("Proveedor C", 3, 20, False, False)

proveedor_recomendado = recommend_supplier(
    [supplier1, supplier2, supplier3]
)

print("Proveedor recomendado:", proveedor_recomendado.name)
