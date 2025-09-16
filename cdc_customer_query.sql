SELECT
  customer_id,
  first_name,
  last_name,
  email,
  phone_number,
  address,
  city,
  state,
  zip_code,
  registration_date,
  last_login_time,
  customer_status,
  last_update_time
FROM
  `viputest-sandbox-745450.cq_demo.customer_data`
WHERE
  last_update_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 DAY)