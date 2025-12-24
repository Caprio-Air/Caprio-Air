class DatabaseRouter:
    """
    数据库路由
    根据应用和模型路由到不同的数据库
    """

    def db_for_read(self, model, **hints):
        """
        读取操作的路由
        """
        if model._meta.app_label == 'api':
            # 可以根据模型名或其他条件路由到不同的数据库
            model_name = model._meta.model_name.lower()

            if 'mongo' in model_name or 'nosql' in model_name:
                return 'mongodb'
            elif 'secondary' in model_name:
                return 'secondary'
            else:
                return 'default'
        return None

    def db_for_write(self, model, **hints):
        """
        写入操作的路由
        """
        return self.db_for_read(model, **hints)

    def allow_relation(self, obj1, obj2, **hints):
        """
        是否允许关联
        """
        # 允许同一数据库中的模型关联
        db1 = self.db_for_read(obj1.__class__)
        db2 = self.db_for_read(obj2.__class__)

        if db1 and db2:
            return db1 == db2
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """
        是否允许迁移
        """
        # 我们不创建新表，只使用现有数据库
        return False