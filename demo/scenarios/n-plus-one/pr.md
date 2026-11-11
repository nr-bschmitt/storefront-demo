Refactor catalog listing and simplify discount lookup

## Summary
- Split product listing enrichment (stock, ratings) into `_product_details` for readability
- Add `category_rank` to product listings
- Simplify discount code lookup and stock handling in pricing

## Testing
- Unit tests pass
