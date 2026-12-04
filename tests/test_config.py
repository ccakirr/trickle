# TODO: Implement related tests:

# [ ] test_valid_config
# All parameters are valid.
# Expected: No exception

# [ ] test_negative_record_size
# max_record_size: -100
# Expected: INVALID_MAX_RECORD_SIZE

# [ ] test_zero_record_size
# max_record_size: 0
# Expected: INVALID_MAX_RECORD_SIZE

# [ ] test_boolean_record_size
# max_record_size: True
# Expected: INVALID_MAX_RECORD_SIZE

# [ ] test_invalid_schema
# Pass a list as schema.
# Expected: INVALID_SCHEMA

# [ ] test_invalid_schema_key
# Use an integer key inside schema.
# Expected: INVALID_SCHEMA_KEY

# [ ] test_invalid_schema_type
# Use a string instead of a Python type as schema value.
# Expected: INVALID_SCHEMA_TYPE

# [ ] test_invalid_path
# Pass None as file path.
# Expected: INVALID_PATH

# [ ] test_missing_input_file
# Non-existent input file.
# Expected: INPUT_FILE_NOT_FOUND

# [ ] test_input_is_directory
# Pass a directory as input.
# Expected: INVALID_INPUT_PATH

# [ ] test_new_output_file
# Output file that does not exist yet.
# Expected: No exception

# [ ] test_invalid_output_directory
# Non-existent parent directory.
# Expected: INVALID_OUTPUT_PATH

# [ ] test_output_is_directory
# Pass a directory as output.
# Expected: INVALID_OUTPUT_FILE

# [ ] test_same_file
# Input and output are the same file.
# Expected: FILE_PATH_CONFLICT

# [ ] test_same_file_alias
# Same file via hard link or symbolic link.
# Expected: FILE_PATH_CONFLICT
