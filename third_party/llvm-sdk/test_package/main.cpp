#include <clang/CodeGen/CodeGenAction.h>
#include <clang/Tooling/Tooling.h>
#include <llvm/ExecutionEngine/Orc/LLJIT.h>
#include <llvm/ExecutionEngine/Orc/ThreadSafeModule.h>
#include <llvm/IR/LLVMContext.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/Error.h>
#include <llvm/Support/TargetSelect.h>
#include <llvm/Support/raw_ostream.h>

#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace {

class EmitModule final : public clang::EmitLLVMOnlyAction {
public:
    EmitModule(llvm::LLVMContext &context, std::unique_ptr<llvm::Module> &output)
        : EmitLLVMOnlyAction(&context), output(output) {}

private:
    void EndSourceFileAction() override {
        clang::EmitLLVMOnlyAction::EndSourceFileAction();
        output = takeModule();
    }

    std::unique_ptr<llvm::Module> &output;
};

} // namespace

int main() {
    if (llvm::InitializeNativeTarget() || llvm::InitializeNativeTargetAsmPrinter()) {
        llvm::errs() << "Could not initialize the native LLVM backend\n";
        return 1;
    }

    llvm::ExitOnError check("LLVM/Clang SDK test: ");
    auto jit = check(llvm::orc::LLJITBuilder().create());
    auto context = std::make_unique<llvm::LLVMContext>();
    std::unique_ptr<llvm::Module> module;

    // Use a Clang resource header and a C++ template, without requiring a
    // particular version of the platform C++ standard library headers.
    constexpr char source[] = R"cpp(
        #include <stddef.h>
        static_assert(sizeof(size_t) == sizeof(void *));

        template <typename T> T twice(T value) {
            return value + value;
        }

        extern "C" int answer(int value) {
            return twice(value) + 2;
        }
    )cpp";
    const std::vector<std::string> arguments{
        "-std=c++17",
        "-nostdlibinc",
        "-nostdinc++",
        "-resource-dir",
        CLANG_RESOURCE_DIR,
        "--target=" + jit->getTargetTriple().str(),
    };

    if (!clang::tooling::runToolOnCodeWithArgs(
            std::make_unique<EmitModule>(*context, module), source, arguments,
            "input.cc", "clang++") ||
        !module || llvm::verifyModule(*module, &llvm::errs())) {
        llvm::errs() << "Clang did not produce valid LLVM IR\n";
        return 1;
    }

    check(jit->addIRModule(
        llvm::orc::ThreadSafeModule(std::move(module), std::move(context))));
    auto answer = check(jit->lookup("answer")).toPtr<int(int)>();
    const int result = answer(20);
    if (result != 42) {
        llvm::errs() << "Expected 42 from the JIT, got " << result << '\n';
        return 1;
    }

    llvm::outs() << "Clang C++ -> LLVM IR -> ORC JIT: " << result << '\n';
    return 0;
}
