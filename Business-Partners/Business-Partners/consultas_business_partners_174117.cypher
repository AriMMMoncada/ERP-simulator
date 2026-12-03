CREATE (s:Supplier {
    name: 'Proveedor A',
    leadTimeDays: 10,
    preferredVendor: false
});

CREATE (s:Supplier {
    name: 'Proveedor B',
    leadTimeDays: 5,
    preferredVendor: true
});

MATCH (s:Supplier)
RETURN s;
