from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("VerifySemiconductorData") \
    .getOrCreate()

df = spark.read.parquet(
    r"C:\Users\salma\Downloads\SEMICONDUCTOR PROJECT\processed"
)

df.printSchema()

df.show(10, truncate=False)

print("Total rows:", df.count())