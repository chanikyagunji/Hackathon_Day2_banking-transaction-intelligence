"""Clean -> detect -> dashboard. MySQL steps are separate (see README)."""
import dashboard
import detect
import etl

if __name__ == "__main__":
    etl.run()
    detect.run()
    dashboard.main()
