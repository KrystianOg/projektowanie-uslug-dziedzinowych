<!-- eslint-disable vue/multi-word-component-names -->
<template>
  <header>
    <div class="wrapper">
      <div class="logo">
        <h2>📈 Trading System</h2>
      </div>
      <nav>
        <div class="nav-section">
          <span class="nav-title">Dashboard</span>
          <RouterLink to="/">Home</RouterLink>
        </div>
        <div class="nav-section">
          <span class="nav-title">Data</span>
          <RouterLink to="/data/signals">Signals</RouterLink>
          <RouterLink to="/data/articles">Articles</RouterLink>
        </div>
        <div class="nav-section">
          <span class="nav-title">Trading</span>
          <RouterLink to="/trading/live">Live</RouterLink>
          <RouterLink to="/trading/history">History</RouterLink>
          <RouterLink to="/trading/positions">Positions</RouterLink>
        </div>
        <div class="nav-section">
          <span class="nav-title">Analytics</span>
          <RouterLink to="/analytics/performance">Performance</RouterLink>
          <RouterLink to="/analytics/ml-insights">ML Insights</RouterLink>
          <RouterLink to="/analytics/sentiment">Sentiment</RouterLink>
        </div>
        <div class="nav-section">
          <span class="nav-title">System</span>
          <RouterLink to="/risk">Risk</RouterLink>
          <RouterLink to="/configuration">Config</RouterLink>
          <RouterLink to="/logs">Logs</RouterLink>
        </div>
      </nav>
    </div>
  </header>
</template>
<style lang="css" scoped>
header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 0.75rem 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  position: sticky;
  top: 0;
  z-index: 100;
}

.wrapper {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 2rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 2rem;
}

.logo h2 {
  margin: 0;
  color: white;
  font-size: 1.5rem;
  font-weight: 700;
  white-space: nowrap;
}

nav {
  display: flex;
  gap: 2rem;
  flex-wrap: wrap;
  align-items: center;
}

.nav-section {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.nav-title {
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 0.25rem;
}

nav a {
  color: white;
  text-decoration: none;
  font-size: 0.9375rem;
  padding: 0.375rem 0.75rem;
  border-radius: 6px;
  transition: all 0.2s;
  font-weight: 500;
}

nav a:hover {
  background: rgba(255, 255, 255, 0.15);
}

nav a.router-link-exact-active {
  background: rgba(255, 255, 255, 0.25);
  font-weight: 600;
}

@media (max-width: 1024px) {
  .wrapper {
    flex-direction: column;
    align-items: flex-start;
    padding: 1rem;
  }

  nav {
    width: 100%;
    gap: 1rem;
  }

  .nav-section {
    flex-direction: row;
    flex-wrap: wrap;
  }
}
</style>
