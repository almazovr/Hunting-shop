# catalog/review_forms.py
from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    """Форма для добавления отзыва"""

    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(
                choices=[(i, f'{i} ★') for i in range(1, 6)],
                attrs={
                    'class': 'form-control',
                    'style': 'width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 6px; font-size: 16px; margin-top: 5px;'
                }
            ),
            'comment': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                    'placeholder': 'Напишите ваш отзыв здесь...',
                    'style': 'width: 100%; padding: 12px; border: 1px solid #ddd; border-radius: 6px; font-size: 15px; margin-top: 5px; resize: vertical;',
                    'required': True
                }
            ),
        }
        labels = {
            'rating': 'Ваша оценка',
            'comment': 'Текст отзыва',
        }
        error_messages = {
            'rating': {
                'required': 'Пожалуйста, выберите оценку',
            },
            'comment': {
                'required': 'Пожалуйста, напишите отзыв',
            },
        }