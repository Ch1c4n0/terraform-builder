# Tests with `terraform test`

Worth it for reusable modules, conditionals and validations. Do not test whether the provider works (creating a bucket named X and checking that the name is X proves nothing): test **your** logic.

By default `terraform test` runs `apply` and **creates real resources**. With `mock_provider` (Terraform 1.7+), the providers are simulated: no account, no cost. `validate.py` only runs tests in which every file has `mock_provider`; mock **all** the providers used.

`tests/main.tftest.hcl`:

```hcl
mock_provider "aws" {}

variables {
  name        = "app"
  environment = "dev"
}

run "no_protection_in_dev" {
  command = plan

  assert {
    condition     = aws_db_instance.main.deletion_protection == false
    error_message = "Dev must not have deletion protection."
  }
}

run "rejects_invalid_environment" {
  command = plan

  variables {
    environment = "banana"
  }

  expect_failures = [var.environment]
}
```

- With `command = plan`, attributes that only exist after creation (such as `arn`) are unknown: do not use them in the `assert`.
- The mock invents random text. If a resource requires a valid format (ARN, policy JSON), define it with `mock_resource` or `mock_data` and `defaults`.
- Two or three good tests are enough: the normal path, each side of the conditional and one invalid input.
