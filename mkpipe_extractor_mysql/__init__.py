from mkpipe.spark import JdbcExtractor

JAR_PACKAGES = ['com.mysql:mysql-connector-j:9.1.0']


class MysqlExtractor(JdbcExtractor, variant='mysql'):
    driver_name = 'mysql'
    driver_jdbc = 'com.mysql.cj.jdbc.Driver'

    def _tz_schema_clause(self, table):
        name = table.name.strip()
        if '.' in name:
            schema_part, _, table_part = name.rpartition('.')
            return (
                f'table_schema = {self._quote_literal(schema_part)} '
                f'AND table_name = {self._quote_literal(table_part)}'
            )
        return (
            f'table_schema = DATABASE() '
            f'AND table_name = {self._quote_literal(name)}'
        )

    def _tz_type_aware(self, data_type):
        # MySQL/MariaDB TIMESTAMP stores a UTC instant; DATETIME is naive.
        return str(data_type).strip().lower() == 'timestamp'


    def watermark_literal(self, value, table, spark=None):
        # TIMESTAMP watermarks are canonical UTC (+00). MySQL/MariaDB parse
        # timestamp literals in the session timezone, so shift the UTC wall
        # time by the current session offset instead of relying on the
        # version-dependent offset-in-literal support.
        if value.endswith('+00'):
            return (
                f"DATE_ADD('{value[:-3]}', INTERVAL "
                "TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(), NOW()) SECOND)"
            )
        return f"'{value}'"
    def build_jdbc_url(self):
        return (
            f'jdbc:{self.driver_name}://{self.host}:{self.port}/{self.database}'
            f'?user={self.username}&password={self.password}'
        )
