from rest_framework import status
from rest_framework.test import APITestCase

from .models import Food, FoodCategory


class FoodListTests(APITestCase):
    url = "/api/v1/foods/"

    @classmethod
    def setUpTestData(cls):
        cls.drinks = FoodCategory.objects.create(name_ru="Напитки", order_id=10)
        cls.bakery = FoodCategory.objects.create(name_ru="Выпечка", order_id=20)
        FoodCategory.objects.create(name_ru="Пустая категория")
        hidden_category = FoodCategory.objects.create(name_ru="Скрытая категория")

        tea = Food.objects.create(
            category=cls.drinks,
            code=2,
            internal_code=100,
            name_ru="Чай",
            description_ru="Чай 100 гр",
            cost="123.00",
        )
        cola = Food.objects.create(
            category=cls.drinks, code=1, internal_code=300, name_ru="Кола", cost="123.00"
        )
        roll = Food.objects.create(
            category=cls.bakery, code=3, internal_code=200, name_ru="Булочка", cost="25.50"
        )
        hidden_drink = Food.objects.create(
            category=cls.drinks,
            code=4,
            internal_code=400,
            name_ru="Скрытый напиток",
            cost="100.00",
            is_publish=False,
        )
        Food.objects.create(
            category=hidden_category,
            code=5,
            name_ru="Скрытое блюдо",
            cost="100.00",
            is_publish=False,
        )
        tea.additional.add(roll, hidden_drink, cola)

    def test_returns_published_menu_as_json(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        bakery, drinks = response.json()
        self.assertEqual(bakery["id"], self.bakery.pk)
        self.assertEqual([food["name_ru"] for food in bakery["foods"]], ["Булочка"])
        self.assertEqual([food["name_ru"] for food in drinks["foods"]], ["Чай", "Кола"])

        tea, cola = drinks.pop("foods")
        self.assertEqual(
            drinks,
            {
                "id": self.drinks.pk,
                "name_ru": "Напитки",
                "name_en": None,
                "name_ch": None,
                "order_id": 10,
            },
        )
        self.assertEqual(
            tea,
            {
                "internal_code": 100,
                "code": 2,
                "name_ru": "Чай",
                "description_ru": "Чай 100 гр",
                "description_en": None,
                "description_ch": None,
                "is_vegan": False,
                "is_special": False,
                "cost": "123.00",
                "additional": [300, 200],
            },
        )
        self.assertEqual(cola["additional"], [])

    def test_returns_empty_array_without_published_food(self):
        Food.objects.update(is_publish=False)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), [])

    def test_uses_three_queries_as_the_menu_grows(self):
        with self.assertNumQueries(3):
            response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 2)

        category = FoodCategory.objects.create(name_ru="Десерты")
        Food.objects.bulk_create(
            [
                Food(category=category, code=code, name_ru=f"Десерт {code}", cost="50.00")
                for code in range(10, 20)
            ]
        )

        with self.assertNumQueries(3):
            response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 3)
