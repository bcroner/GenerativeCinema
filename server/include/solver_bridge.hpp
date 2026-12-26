#pragma once
#include <array>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace gc::server {

// Propositional 3-literal clause (positive = var_id, negative = -var_id; 1-indexed)
struct Clause3 {
    std::array<int, 3> literals;
};

// Fast DPLL 3SAT Narrative Consistency Solver
class NarrativeSatSolver {
public:
    explicit NarrativeSatSolver(size_t num_vars) : num_vars_(num_vars) {}

    void add_clause(int l1, int l2, int l3) {
        clauses_.push_back(Clause3{{l1, l2, l3}});
    }

    // Returns a satisfying truth assignment (index 1..num_vars) or std::nullopt if contradictory
    [[nodiscard]] std::optional<std::vector<int>> solve() const {
        std::vector<int> assignment(num_vars_ + 1, 0); // 0 = unassigned, 1 = true, -1 = false
        if (dpll(assignment)) {
            return assignment;
        }
        return std::nullopt;
    }

private:
    static int eval_literal(int lit, const std::vector<int>& assign) noexcept {
        int var = (lit < 0) ? -lit : lit;
        if (var >= static_cast<int>(assign.size()) || assign[var] == 0) return 0;
        bool val = (assign[var] == 1);
        if (lit < 0) val = !val;
        return val ? 1 : -1;
    }

    bool dpll(std::vector<int>& assign) const {
        bool all_satisfied = true;
        int next_unassigned = 0;

        for (const auto& c : clauses_) {
            bool clause_sat = false;
            int unassigned_in_clause = 0;
            for (int lit : c.literals) {
                int res = eval_literal(lit, assign);
                if (res == 1) {
                    clause_sat = true;
                    break;
                }
                if (res == 0) {
                    unassigned_in_clause++;
                    if (next_unassigned == 0) {
                        next_unassigned = (lit < 0) ? -lit : lit;
                    }
                }
            }
            if (!clause_sat) {
                if (unassigned_in_clause == 0) return false; // Conflict
                all_satisfied = false;
            }
        }

        if (all_satisfied) return true;
        if (next_unassigned == 0) return false;

        assign[next_unassigned] = 1;
        if (dpll(assign)) return true;

        assign[next_unassigned] = -1;
        if (dpll(assign)) return true;

        assign[next_unassigned] = 0;
        return false;
    }

    size_t num_vars_;
    std::vector<Clause3> clauses_;
};

} // namespace gc::server
