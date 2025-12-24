from django.db import connections


def call_stored_procedure_value(ProcedureName, parameters, using='default'):
    connection = connections[using]
    with connection.cursor() as cursor:
        cursor.callproc(ProcedureName, parameters)
        row = cursor.fetchone()
        return row[0]


def call_stored_procedure_list(ProcedureName, parameters, using='default'):
    connection = connections[using]
    with connection.cursor() as cursor:
        cursor.callproc(ProcedureName, parameters)
        #columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
        #results = [OrderProduct(**dict(zip(columns, row))) for row in rows]
        return rows


def call_stored_procedure_entity_list(ProcedureName, parameters, using='default'):
    connection = connections[using]
    with connection.cursor() as cursor:
        cursor.callproc(ProcedureName, parameters)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
        entityResults = []
        if columns and rows:
            for row in rows:
                entityRow = {}
                for col in range(len(columns)):
                    entityRow[columns[col]] = row[col]
                entityResults.append(entityRow)
        return entityResults


def call_stored_procedure_entity_table_list(ProcedureName, parameters, using='default'):
    connection = connections[using]
    """
    执行存储过程并处理多个返回的结果集

    Args:
        ProcedureName (str): 存储过程名称
        parameters (tuple): 存储过程参数

    Returns:
        list: 包含多个结果集的列表，每个结果集是一个字典列表
    """
    with connection.cursor() as cursor:
        # 执行存储过程
        cursor.callproc(ProcedureName, parameters)
        all_results = []
        # 处理第一个结果集
        if cursor.description:
            columns = [col[0] for col in cursor.description]
            rows = cursor.fetchall()
            entityResults = []

            if columns and rows:
                for row in rows:
                    entityRow = {}
                    for col in range(len(columns)):
                        entityRow[columns[col]] = row[col]
                    entityResults.append(entityRow)
            all_results.append(entityResults)

        # 处理后续结果集
        while cursor.nextset():
            if cursor.description:
                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()
                entityResults = []

                if columns and rows:
                    for row in rows:
                        entityRow = {}
                        for col in range(len(columns)):
                            entityRow[columns[col]] = row[col]
                        entityResults.append(entityRow)
                all_results.append(entityResults)
        return all_results