#include <jemalloc/jemalloc.h>

#include <cstddef>
#include <cstdio>
#include <cstring>

int main() {
    constexpr std::size_t bytes = 96;
    void* allocation = je_malloc(bytes);
    if (allocation == nullptr) {
        std::fputs("jemalloc allocation failed\n", stderr);
        return 1;
    }

    const std::size_t usable_size = je_malloc_usable_size(allocation);
    je_free(allocation);
    if (usable_size < bytes) {
        std::fputs("jemalloc reported an insufficient allocation size\n", stderr);
        return 1;
    }

    const char* version = nullptr;
    std::size_t version_size = sizeof(version);
    if (je_mallctl("version", &version, &version_size, nullptr, 0) != 0 ||
        version == nullptr || std::strcmp(version, JEMALLOC_VERSION) != 0) {
        std::fputs("jemalloc runtime version differs from the header\n", stderr);
        return 1;
    }

    std::printf("jemalloc %s allocation check passed\n", version);
    return 0;
}
