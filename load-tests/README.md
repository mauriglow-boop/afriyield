# AfriYield Load Testing Suite

This directory contains comprehensive load testing scripts for the AfriYield DeFi platform using [k6](https://k6.io/). The test suite validates performance, scalability, and reliability across all platform components.

## Test Coverage

### 1. API Load Testing (`api_load_test.js`)
- **Backend API endpoints**: Authentication, portfolio, analytics, transactions, staking, governance
- **User scenarios**: Login, data retrieval, staking actions, voting
- **Load pattern**: Gradual ramp-up to 200 concurrent users
- **Performance targets**: 95% of requests < 500ms, error rate < 10%

### 2. Frontend Load Testing (`frontend_load_test.js`)
- **Page loads**: Dashboard, analytics, portfolio, staking, governance pages
- **User interactions**: Navigation, form submissions, API calls
- **Device simulation**: Multiple user agents (desktop, mobile, tablet)
- **Asset loading**: CSS, JavaScript, images, favicons
- **Performance targets**: 95% of page loads < 800ms, error rate < 5%

### 3. Smart Contract Load Testing (`smart_contract_load_test.js`)
- **Blockchain interactions**: RPC calls, contract reads, gas estimation
- **Contract functions**: Vault deposits, staking balances, governance proposals
- **Network monitoring**: Block numbers, gas prices, event logs
- **Load pattern**: Up to 50 concurrent blockchain operations
- **Performance targets**: 95% of operations < 1500ms, error rate < 10%

## Prerequisites

### Required Software
- [k6](https://k6.io/docs/get-started/installation/) - Load testing tool
- [jq](https://stedolan.github.io/jq/download/) - JSON processor for reports
- Docker and docker-compose (for running the application)

### Environment Setup
1. **Start the application**:
   ```bash
   # From project root
   docker-compose up -d
   ```

2. **Verify services are running**:
   ```bash
   curl http://localhost:8000/api/health/
   curl http://localhost:3000
   ```

3. **Configure environment variables** (optional):
   ```bash
   export BASE_URL=http://localhost:8000
   export FRONTEND_URL=http://localhost:3000
   export RPC_URL=https://mainnet.infura.io/v3/YOUR_INFURA_KEY
   ```

## Running Tests

### Quick Start
```bash
# Make the runner executable
chmod +x load-tests/run_load_tests.sh

# Run all load tests
./load-tests/run_load_tests.sh
```

### Individual Test Execution
```bash
# API load testing only
k6 run load-tests/api_load_test.js

# Frontend load testing only
k6 run load-tests/frontend_load_test.js

# Smart contract load testing only
k6 run load-tests/smart_contract_load_test.js
```

### Custom Configuration
```bash
# Run with custom environment
BASE_URL=http://staging.afriyield.com k6 run load-tests/api_load_test.js

# Run with different load pattern
k6 run --vus 100 --duration 30s load-tests/api_load_test.js
```

## Test Results

### Output Files
- **JSON results**: `load-tests/results/{test_name}_{timestamp}.json`
- **Summary report**: `load-tests/results/load_test_summary_{timestamp}.md`
- **Real-time metrics**: Console output during test execution

### Key Metrics
- **Response Time**: p95, p99, average response times
- **Error Rate**: HTTP error percentage
- **Throughput**: Requests per second
- **Custom Metrics**:
  - `page_load_time`: Frontend page load times
  - `transaction_time`: Blockchain transaction times
  - `gas_used`: Gas consumption estimates

## Performance Benchmarks

### Target Performance
- **API Endpoints**: < 500ms p95 response time
- **Page Loads**: < 800ms p95 load time
- **Blockchain Operations**: < 1500ms p95 completion time
- **Error Rate**: < 10% across all tests
- **Concurrent Users**: Support 200+ simultaneous users

### Scaling Expectations
- **Linear scaling**: Performance should degrade gracefully under load
- **Resource usage**: Monitor CPU, memory, and network utilization
- **Database performance**: Query optimization and connection pooling
- **Cache effectiveness**: Redis/cache hit rates under load

## Troubleshooting

### Common Issues

1. **k6 not found**:
   ```bash
   # Install k6
   curl -s https://dl.k6.io/key.gpg | sudo apt-key add -
   sudo apt-get update && sudo apt-get install k6
   ```

2. **Services not running**:
   ```bash
   # Start all services
   docker-compose up -d

   # Check service health
   docker-compose ps
   ```

3. **High error rates**:
   - Check application logs: `docker-compose logs backend`
   - Verify database connections
   - Monitor system resources

4. **Slow response times**:
   - Check network latency
   - Monitor database query performance
   - Verify caching is working

### Debug Mode
```bash
# Run with verbose output
k6 run --verbose load-tests/api_load_test.js

# Run with HTTP debug logging
k6 run --http-debug load-tests/api_load_test.js
```

## CI/CD Integration

### GitHub Actions Example
```yaml
- name: Run Load Tests
  run: |
    chmod +x load-tests/run_load_tests.sh
    ./load-tests/run_load_tests.sh

- name: Upload Test Results
  uses: actions/upload-artifact@v2
  with:
    name: load-test-results
    path: load-tests/results/
```

### Performance Regression Detection
- Compare results against baseline metrics
- Set up alerts for performance degradation
- Automated reporting to development team

## Best Practices

### Test Design
- **Realistic scenarios**: Model actual user behavior patterns
- **Gradual load increase**: Allow system warm-up time
- **Mixed workloads**: Combine read and write operations
- **Error simulation**: Test system resilience

### Monitoring
- **Application metrics**: Response times, error rates, throughput
- **System metrics**: CPU, memory, disk I/O, network
- **Database metrics**: Query performance, connection pools
- **External dependencies**: Blockchain RPC, external APIs

### Maintenance
- **Regular execution**: Run tests weekly in staging
- **Update thresholds**: Adjust based on system evolution
- **Version control**: Keep test scripts in version control
- **Documentation**: Update this README with changes

## Contributing

When adding new load tests:

1. Follow the existing naming convention
2. Include comprehensive checks and assertions
3. Add appropriate thresholds and metrics
4. Update this README with new test descriptions
5. Test locally before committing

## Support

For questions or issues with load testing:
- Check the [k6 documentation](https://k6.io/docs/)
- Review application logs for errors
- Monitor system resources during test execution
- Compare results against established baselines