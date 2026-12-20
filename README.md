# Google Play | Do widely installed apps have better ratings?

Review counts track install milestones closely. Star ratings show little overall association with reach, and missing ratings make smaller apps particularly difficult to compare.

## Data and question

The [instructor-listed CSV](https://raw.githubusercontent.com/krishnaik06/playstore-Dataset/main/googleplaystore.csv) is a historical snapshot of Google Play listings. This project compares reach, user feedback and pricing across categories and examines which listings have published ratings.

App identifies a displayed title. Category and Genres describe its market segment, while Content Rating describes the intended audience. Rating measures stars and Reviews counts feedback. Installs gives a **lower bound** such as 10,000+. Type and Price describe the upfront charge. Size, Android Ver and Current Ver describe the download, platform requirements and release. Last Updated dates the latest listed update.

## Reproduce

Use Python 3.14 (tested on Windows). Download all files into one directory, open a terminal there and run

~~~sh
python -m pip install -r requirements.txt
python analysis.py
~~~

The script reads googleplaystore.csv unchanged, prints samples, types, deep memory usage, descriptive tables, missing counts and quality checks, then regenerates processed.csv and patterns.png. Assertions stop execution if expected data constraints fail. The input is included so no network access is needed after installation.

## Cleaning audit

The original **10,841 rows × 13 columns** used 2,267,814 bytes in the test environment. Memory varies with string storage. Removing 483 identical rows prevented repeated listings from receiving extra weight. One shifted row had a rating of 19 and "Free" under installs. Its category could not be recovered reliably, so it was excluded.

Whitespace was trimmed, currency and install labels converted to numbers, reviews parsed as integers and dates parsed explicitly. The sole missing Type was inferred from price. All retained pricing labels agreed with price. Missing version metadata was left unknown. Of 10,357 valid distinct rows, 698 additional entries shared a title. The latest update won, with more reviews breaking ties. Titles can represent different apps, and this rule can favor popular versions. Package identifiers would improve matching.

The final **9,659 rows × 24 columns** preserve 1,463 unknown ratings. Rating statistics use available values only. Pairwise correlations omit missing values separately for each pair. The paid-price screen uses the upper quartile plus 1.5 times the interquartile range. High prices were retained because the threshold alone cannot establish an error.

## Findings

![Six charts showing categories, ratings, missingness, review counts, rating spread and correlations](patterns.png)

1. FAMILY contains 1,874 titles, almost twice GAME (946). An overall average gives these segments substantial weight.
2. Free apps account for 8,905 of 9,659 titles (92.2%). The paid sample is much smaller.
3. Median install floors are 100,000 for free apps and 1,000 for paid apps. These milestones cannot establish the effect of charging a fee.
4. The median paid price is $2.99. The 73 prices above $10.24 reach $400, making the median useful for describing a typical listing.
5. Among 8,196 rated titles, 76.7% reach four stars and the median is 4.3. A four-star cutoff distinguishes relatively few low-rated titles.
6. Missing ratings fall from 64.36% below 1,000 installs to 10.16% in the next band and 0.06% at one million or more. A rated-only sample underrepresents small apps.
7. Rating standard deviation falls across all four reach bands, from 0.86 to 0.32 stars. Published scores cluster more tightly among widely installed titles.
8. Reviews and install floors have a Spearman correlation of 0.968. Both largely capture audience scale.
9. Stars and install floors have a rank correlation of just 0.027. Higher reach gives little indication of where a title ranks by stars.
10. Time since update correlates negatively with install floor (−0.332). Popular apps may also have more resources for maintenance.
11. Below 1,000 installs, rated free titles have a higher median than paid titles (4.7 versus 4.4). At 100,000–999,999 the order reverses (4.2 versus 4.5). The latter paid group contains only 93 rated titles.
12. Size and install floor show a modest positive association (0.311). Device-dependent sizes exclude 1,229 titles from that comparison.

## Engineered features

| Field | Calculation and use |
|---|---|
| size_mb | Interpret M as MB and k as 0.001 MB for comparable download sizes. Device-specific sizes remain unknown. |
| android_major | First major version number for broad compatibility comparisons. Minor versions and upper bounds are lost. |
| update_age_days | Days since update relative to August 8, 2018, the latest observed update. Measures relative freshness. |
| genre_count | Count semicolon-separated labels to distinguish single and multiple tags. |
| secondary_genre | Second label for cross-genre analysis. Blank for single-tag titles. |
| log_reviews | Natural log of one plus reviews compresses extreme counts and preserves zero. |
| reach | Group install floors at 1k, 100k and 1M to compare audience sizes. |
| price_band | Separate free, up to $2, over $2 through $10, and higher prices for pricing comparisons. |
| review_percentile | Within-category review rank divided by group size, averaging ties. Benchmarks visibility among peers. |
| rating_gap | Stars minus category median to identify above-median titles. Unknown for unrated apps. |
| reviews_per_1k_floor | Reviews times 1,000 divided by install floor. Undefined at zero. This upper-bound proxy can overstate reviews per thousand actual installs. |

The script checks ranges, null patterns, numeric transformations and bin coverage. These features support descriptive analysis. For prediction, split before fitting category benchmarks, use only information available at prediction time and exclude the target and all its derivatives. For example, omit rating_gap when estimating stars and both reach and reviews_per_1k_floor when estimating installs. Use the prediction date for update age.

## Conclusion

Compare review volume within categories and report rating coverage alongside scores. Reach bands reveal how much the available evidence changes across audience sizes. This historical sample cannot establish growth over time, causes of adoption or current store conditions.
