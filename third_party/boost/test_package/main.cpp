#include <boost/filesystem.hpp>
#include <boost/mp11.hpp>
#include <boost/version.hpp>

#include <iostream>

using Types = boost::mp11::mp_list<int, double, int>;
static_assert(boost::mp11::mp_count<Types, int>::value == 2);

int main() {
    boost::system::error_code error;
    const auto directory = boost::filesystem::current_path(error);
    if (error || !directory.is_absolute()) {
        std::cerr << "Boost.Filesystem could not resolve the current directory: " << error.message() << '\n';
        return 1;
    }

    std::cout << "Boost " << BOOST_LIB_VERSION << " filesystem and mp11 checks passed\n";
    return 0;
}
