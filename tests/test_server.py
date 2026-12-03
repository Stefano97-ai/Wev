import unittest

from server import CATEGORICAL, NUMERIC, predict, validate


def example():
    data = {key: low for key, (low, _) in NUMERIC.items()}
    data.update({key: options[0] for key, options in CATEGORICAL.items()})
    data.update(G1=10, G2=10, age=16, absences=2, studytime=2, health=5,
                Medu=2, Fedu=2, famrel=4, freetime=3, goout=3, Walc=2)
    return data


class PredictorContractTests(unittest.TestCase):
    def test_model_produces_class_probabilities(self):
        result = predict(example())
        self.assertIn(result['level'], ['Bajo', 'Medio', 'Alto'])
        self.assertEqual(set(result['probabilities']), {'Bajo', 'Medio', 'Alto'})
        self.assertAlmostEqual(sum(result['probabilities'].values()), 1.0)
        self.assertTrue(all(0 <= v <= 1 for v in result['probabilities'].values()))

    def test_missing_input_is_rejected(self):
        data = example()
        del data['G2']
        with self.assertRaises(ValueError):
            validate(data)

    def test_invalid_grades_rejected(self):
        for value in [-1, 21, 10.5, float('nan'), True, '10']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate({**example(), 'G1': value})

    def test_unknown_category_is_rejected(self):
        with self.assertRaises(ValueError):
            validate({**example(), 'school': 'unknown'})

    def test_personal_identifiers_are_not_model_inputs(self):
        with self.assertRaises(ValueError):
            validate({**example(), 'name': 'Demo'})


if __name__ == '__main__':
    unittest.main()
