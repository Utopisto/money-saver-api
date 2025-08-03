from djoser.serializers import UserSerializer as BaseUserSerializer, UserCreateSerializer as BaseUserCreateSerializer


class UserSerializer(BaseUserSerializer):
    """
    Кастомный сериализатор для просмотра и редактирования профиля пользователя.
    Добавляем first_name и last_name.
    """
    class Meta(BaseUserSerializer.Meta):
        fields = ('id', 'email', 'first_name', 'last_name')


class UserCreateSerializer(BaseUserCreateSerializer):
    """
    Кастомный сериализатор для создания пользователя.
    Добавляем возможность указывать first_name и last_name при регистрации.
    """
    class Meta(BaseUserCreateSerializer.Meta):
        fields = ('email', 'password', 'first_name', 'last_name') 