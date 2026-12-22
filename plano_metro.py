"""Plano simplificado del Metro de Madrid. Todos los costes son minutos SIMULADOS."""

# nombre: (x, y, minutos de transbordo, extra de transbordo en hora punta)
ESTACIONES = {
    "Moncloa": (1.0, 9.0, 3, 0), "Argüelles": (1.6, 8.0, 3, 0),
    "Guzmán el Bueno": (2.6, 10.6, 3, 0), "Cuatro Caminos": (4.6, 11.0, 4, 0),
    "Nuevos Ministerios": (6.8, 11.0, 5, 2), "Avenida de América": (10.2, 9.8, 4, 2),
    "Gregorio Marañón": (7.0, 9.4, 3, 0), "San Bernardo": (3.6, 8.0, 3, 0),
    "Bilbao": (5.0, 8.2, 3, 0), "Alonso Martínez": (6.6, 7.6, 3, 0),
    "Rubén Darío": (8.2, 8.3, 3, 0), "Diego de León": (10.4, 8.4, 4, 0),
    "Tribunal": (5.0, 7.0, 3, 0), "Plaza de España": (2.6, 6.2, 5, 0),
    "Príncipe Pío": (0.8, 5.0, 4, 0), "Gran Vía": (5.0, 5.8, 3, 0),
    "Callao": (3.9, 5.4, 3, 0), "Ópera": (3.0, 4.2, 3, 0), "Sol": (5.0, 4.2, 4, 3),
    "Sevilla": (6.2, 4.6, 3, 0), "Banco de España": (7.3, 5.0, 3, 0),
    "Retiro": (8.7, 5.6, 3, 0), "Serrano": (8.6, 6.9, 3, 0),
    "Goya": (10.4, 6.5, 3, 0), "Manuel Becerra": (11.8, 6.8, 3, 0),
    "Sainz de Baranda": (11.0, 4.0, 3, 0), "Atocha": (6.6, 2.4, 3, 0),
    "Pacífico": (8.6, 1.6, 3, 0), "Méndez Álvaro": (7.4, 0.5, 3, 0),
    "Embajadores": (4.6, 2.0, 3, 0), "Legazpi": (4.4, 0.5, 3, 0),
}

# id: (color, factor hora punta, circular, estaciones, minutos entre consecutivas)
LINEAS = {
    "L1": ("#38a9e0", 1.4, False,
           ["Cuatro Caminos", "Bilbao", "Tribunal", "Gran Vía", "Sol", "Atocha", "Pacífico"],
           [5, 2, 2, 2, 5, 4]),
    "L2": ("#e2231a", 1.0, False,
           ["Cuatro Caminos", "San Bernardo", "Ópera", "Sol", "Sevilla", "Banco de España",
            "Retiro", "Goya", "Manuel Becerra"], [5, 5, 2, 2, 2, 3, 4, 2]),
    "L3": ("#e6b800", 1.0, False,
           ["Moncloa", "Argüelles", "Plaza de España", "Callao", "Sol", "Embajadores", "Legazpi"],
           [2, 3, 2, 2, 4, 6]),
    "L4": ("#8b4a2b", 1.0, False,
           ["Argüelles", "San Bernardo", "Bilbao", "Alonso Martínez", "Serrano", "Goya",
            "Diego de León", "Avenida de América"], [2, 2, 2, 4, 4, 4, 2]),
    "L5": ("#5aa832", 1.0, False,
           ["Ópera", "Callao", "Gran Vía", "Alonso Martínez", "Rubén Darío", "Diego de León"],
           [2, 1, 3, 2, 4]),
    "L6": ("#8c8c8c", 1.4, True,
           ["Moncloa", "Argüelles", "Príncipe Pío", "Legazpi", "Méndez Álvaro", "Pacífico",
            "Sainz de Baranda", "Manuel Becerra", "Diego de León", "Avenida de América",
            "Nuevos Ministerios", "Cuatro Caminos", "Guzmán el Bueno"],
           [2, 3, 14, 4, 3, 4, 4, 2, 2, 4, 2, 2, 4]),
    "L10": ("#0b3d91", 1.25, False,
            ["Nuevos Ministerios", "Gregorio Marañón", "Alonso Martínez", "Tribunal",
             "Plaza de España", "Príncipe Pío"], [2, 2, 2, 3, 2]),
}

# Escenarios académicos: (nodo origen, nodo destino, minutos negativos)
BONUS_4A = (("Ópera", "L2"), ("Plaza de España", "L3"), -4)
BONUS_4B = (("Callao", "L3"), ("Gran Vía", "L1"), -10)