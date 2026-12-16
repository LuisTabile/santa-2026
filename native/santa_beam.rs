//! Authorial bounded expression search for Santa 2026.
//!
//! This executable receives puzzle parameters only. Python owns CSV handling
//! and independently replays every returned register program.

use std::collections::{HashMap, HashSet};
use std::io::{self, BufRead, Write};

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
enum Operator {
    Add,
    Subtract,
    Multiply,
    Divide,
}

impl Operator {
    fn symbol(self) -> char {
        match self {
            Self::Add => '+',
            Self::Subtract => '-',
            Self::Multiply => '*',
            Self::Divide => '/',
        }
    }
}

#[derive(Clone, Debug)]
struct Node {
    value: i64,
    operator: Option<Operator>,
    left: Option<usize>,
    right: Option<usize>,
}

#[derive(Clone, Default)]
struct ValueDag {
    nodes: Vec<Node>,
    by_value: HashMap<i64, usize>,
}

impl ValueDag {
    fn add_start(&mut self, value: i64) -> usize {
        if let Some(&node_id) = self.by_value.get(&value) {
            return node_id;
        }
        let node_id = self.nodes.len();
        self.nodes.push(Node {
            value,
            operator: None,
            left: None,
            right: None,
        });
        self.by_value.insert(value, node_id);
        node_id
    }

    fn add_operation(
        &mut self,
        operator: Operator,
        left: usize,
        right: usize,
        limit: i64,
    ) -> Option<usize> {
        let left_value = self.nodes[left].value;
        let right_value = self.nodes[right].value;
        let value = apply(operator, left_value, right_value, limit)?;
        if let Some(&node_id) = self.by_value.get(&value) {
            return Some(node_id);
        }
        let node_id = self.nodes.len();
        self.nodes.push(Node {
            value,
            operator: Some(operator),
            left: Some(left),
            right: Some(right),
        });
        self.by_value.insert(value, node_id);
        Some(node_id)
    }

    fn update_inactive_recipe(
        &mut self,
        operator: Operator,
        left: usize,
        right: usize,
        expected: i64,
        limit: i64,
        active: &HashSet<usize>,
    ) -> Option<usize> {
        let left_value = self.nodes[left].value;
        let right_value = self.nodes[right].value;
        if apply(operator, left_value, right_value, limit)? != expected {
            return None;
        }
        let &existing = self.by_value.get(&expected)?;
        if active.contains(&existing)
            || self.depends_on(left, existing)
            || self.depends_on(right, existing)
        {
            return Some(existing);
        }
        self.nodes[existing] = Node {
            value: expected,
            operator: Some(operator),
            left: Some(left),
            right: Some(right),
        };
        Some(existing)
    }

    fn depends_on(&self, node_id: usize, sought: usize) -> bool {
        if node_id == sought {
            return true;
        }
        let Some(left) = self.nodes[node_id].left else {
            return false;
        };
        let right = self.nodes[node_id].right.expect("operation has two operands");
        self.depends_on(left, sought) || self.depends_on(right, sought)
    }

    fn marginal_cost(&self, root: usize, active: &HashSet<usize>) -> u16 {
        fn visit(
            dag: &ValueDag,
            node_id: usize,
            active: &HashSet<usize>,
            visited: &mut HashSet<usize>,
        ) {
            if active.contains(&node_id) || !visited.insert(node_id) {
                return;
            }
            if let Some(left) = dag.nodes[node_id].left {
                visit(dag, left, active, visited);
                visit(
                    dag,
                    dag.nodes[node_id].right.expect("operation has two operands"),
                    active,
                    visited,
                );
            }
        }

        let mut visited = HashSet::new();
        visit(self, root, active, &mut visited);
        visited.len().min(u16::MAX as usize) as u16
    }

    fn activate_cone(&self, root: usize, active: &mut HashSet<usize>) {
        if !active.insert(root) {
            return;
        }
        if let Some(left) = self.nodes[root].left {
            self.activate_cone(left, active);
            self.activate_cone(
                self.nodes[root].right.expect("operation has two operands"),
                active,
            );
        }
    }

    fn ensure_binary(&mut self, value: i64, one: usize, limit: i64) -> usize {
        if let Some(&node_id) = self.by_value.get(&value) {
            return node_id;
        }
        if value == 1 {
            return one;
        }
        let half = value / 2;
        let half_id = self.ensure_binary(half, one, limit);
        let doubled = self
            .add_operation(Operator::Add, half_id, half_id, limit)
            .expect("a binary prefix stays below its positive target");
        if value % 2 == 0 {
            doubled
        } else {
            self.add_operation(Operator::Add, doubled, one, limit)
                .expect("a binary prefix stays below its positive target")
        }
    }

    fn ensure_radix(&mut self, value: i64, radix: i64, one: usize, limit: i64) -> usize {
        if let Some(&node_id) = self.by_value.get(&value) {
            return node_id;
        }
        let radix_node = self.ensure_binary(radix, one, limit);
        let mut digits = Vec::new();
        let mut remainder = value;
        while remainder > 0 {
            digits.push(remainder % radix);
            remainder /= radix;
        }
        let mut digits = digits.into_iter().rev();
        let leading = digits.next().expect("positive value has a leading digit");
        let mut root = self.ensure_binary(leading, one, limit);
        for digit in digits {
            root = self
                .add_operation(Operator::Multiply, root, radix_node, limit)
                .expect("radix prefix multiplication stays within the value limit");
            if digit > 0 {
                let digit_node = self.ensure_binary(digit, one, limit);
                root = self
                    .add_operation(Operator::Add, root, digit_node, limit)
                    .expect("radix digit addition stays within the value limit");
            }
        }
        root
    }

    fn initialize_basis(&mut self, starts: &[i64], limit: i64) -> Vec<usize> {
        let start_ids: Vec<usize> = starts.iter().map(|&value| self.add_start(value)).collect();
        let one = if let Some(&id) = self.by_value.get(&1) {
            id
        } else {
            self.add_operation(Operator::Divide, start_ids[0], start_ids[0], limit)
                .expect("a starting value divided by itself is one")
        };
        for value in 2..=64.min(limit) {
            self.ensure_binary(value, one, limit);
        }
        let mut power = 2_i64;
        while power <= limit / 2 && power <= (1_i64 << 50) {
            if let Some(&previous) = self.by_value.get(&(power / 2)) {
                self.add_operation(Operator::Add, previous, previous, limit);
            }
            power *= 2;
        }
        start_ids
    }
}

fn apply(operator: Operator, left: i64, right: i64, limit: i64) -> Option<i64> {
    let value = match operator {
        Operator::Add => left.checked_add(right)?,
        Operator::Subtract => left.checked_sub(right)?,
        Operator::Multiply => {
            if left <= 0 || right <= 0 || left > limit / right {
                return None;
            }
            left * right
        }
        Operator::Divide => {
            if right <= 0 || left % right != 0 {
                return None;
            }
            left / right
        }
    };
    (value > 0 && value <= limit).then_some(value)
}

#[derive(Clone, Debug)]
struct LocalExpression {
    value: i64,
    cost: u16,
    global_node: Option<usize>,
    operator: Option<Operator>,
    left: Option<usize>,
    right: Option<usize>,
}

#[derive(Default)]
struct ExpressionCatalog {
    expressions: Vec<LocalExpression>,
    by_value: HashMap<i64, usize>,
}

impl ExpressionCatalog {
    fn add_global(&mut self, dag: &ValueDag, node_id: usize, cost: u16) -> usize {
        let value = dag.nodes[node_id].value;
        if let Some(&existing) = self.by_value.get(&value) {
            if self.expressions[existing].cost <= cost {
                return existing;
            }
            self.expressions[existing] = LocalExpression {
                value,
                cost,
                global_node: Some(node_id),
                operator: None,
                left: None,
                right: None,
            };
            return existing;
        }
        let expression_id = self.expressions.len();
        self.expressions.push(LocalExpression {
            value,
            cost,
            global_node: Some(node_id),
            operator: None,
            left: None,
            right: None,
        });
        self.by_value.insert(value, expression_id);
        expression_id
    }

    fn wire_global_dependencies(&mut self, dag: &ValueDag) {
        for expression_id in 0..self.expressions.len() {
            let Some(node_id) = self.expressions[expression_id].global_node else {
                continue;
            };
            let left = dag.nodes[node_id]
                .left
                .map(|dependency| self.by_value[&dag.nodes[dependency].value]);
            let right = dag.nodes[node_id]
                .right
                .map(|dependency| self.by_value[&dag.nodes[dependency].value]);
            self.expressions[expression_id].left = left;
            self.expressions[expression_id].right = right;
        }
    }

    fn add_combination(
        &mut self,
        operator: Operator,
        left: usize,
        right: usize,
        limit: i64,
    ) -> Option<(usize, bool)> {
        let left_expression = &self.expressions[left];
        let right_expression = &self.expressions[right];
        let value = apply(
            operator,
            left_expression.value,
            right_expression.value,
            limit,
        )?;
        let cost = left_expression
            .cost
            .saturating_add(right_expression.cost)
            .saturating_add(1);
        if let Some(&expression_id) = self.by_value.get(&value) {
            if self.expressions[expression_id].cost <= cost {
                return Some((expression_id, false));
            }
            self.expressions[expression_id] = LocalExpression {
                value,
                cost,
                global_node: None,
                operator: Some(operator),
                left: Some(left),
                right: Some(right),
            };
            return Some((expression_id, true));
        }
        let expression_id = self.expressions.len();
        self.expressions.push(LocalExpression {
            value,
            cost,
            global_node: None,
            operator: Some(operator),
            left: Some(left),
            right: Some(right),
        });
        self.by_value.insert(value, expression_id);
        Some((expression_id, true))
    }

    fn materialize(
        &self,
        expression_id: usize,
        dag: &mut ValueDag,
        active: &HashSet<usize>,
        limit: i64,
        memo: &mut HashMap<usize, usize>,
    ) -> usize {
        if let Some(&node_id) = memo.get(&expression_id) {
            return node_id;
        }
        let expression = &self.expressions[expression_id];
        if let Some(node_id) = expression.global_node {
            memo.insert(expression_id, node_id);
            return node_id;
        }
        let left = self.materialize(
            expression.left.expect("derived expression has a left operand"),
            dag,
            active,
            limit,
            memo,
        );
        let right = self.materialize(
            expression.right.expect("derived expression has a right operand"),
            dag,
            active,
            limit,
            memo,
        );
        let value = expression.value;
        let operator = expression
            .operator
            .expect("derived expression has an operator");
        let node_id = if let Some(&existing) = dag.by_value.get(&value) {
            if active.contains(&existing)
                || dag.marginal_cost(existing, active) <= expression.cost
            {
                existing
            } else {
                dag.update_inactive_recipe(operator, left, right, value, limit, active)
                    .unwrap_or(existing)
            }
        } else {
            dag.add_operation(operator, left, right, i64::MAX)
                .expect("catalog expressions are positive and bounded")
        };
        memo.insert(expression_id, node_id);
        node_id
    }
}

#[derive(Clone, Debug)]
struct Anchor {
    expression_id: usize,
    value: i64,
    rank: (u32, u32, u16, u32, i64),
}

#[derive(Clone, Debug)]
struct ReverseStep {
    current_value: i64,
    previous_value: i64,
    anchor_expression: usize,
    residue_expression: Option<usize>,
    operator: Operator,
    anchor_is_left: bool,
}

#[derive(Clone, Debug)]
struct FrontierState {
    value: i64,
    cost: u16,
    path: Vec<ReverseStep>,
    rank: f64,
}

#[derive(Clone, Debug)]
struct CompletePath {
    total_cost: u16,
    terminal_expression: usize,
    reverse_steps: Vec<ReverseStep>,
    residual: i64,
}

#[derive(Clone, Copy)]
struct SearchConfig {
    beam_width: usize,
    max_depth: usize,
    seed_limit: usize,
    anchor_limit: usize,
    lift_anchor_limit: usize,
    expansion_limit: usize,
    candidate_slack: u16,
    candidate_limit: usize,
    puzzle_beam_width: usize,
    checkpoint_interval: usize,
    parent_diverse_beam: bool,
    radix_fallbacks: bool,
    trace: bool,
}

type RankedPuzzleState<T> = ((u64, usize, Vec<i64>), usize, T);

fn retain_parent_diverse<T>(
    mut ranked_states: Vec<RankedPuzzleState<T>>,
    beam_width: usize,
) -> Vec<RankedPuzzleState<T>> {
    ranked_states.sort_by(|left, right| left.0.cmp(&right.0));
    let mut selected = vec![false; ranked_states.len()];
    let mut seen_parents = HashSet::new();
    let mut selected_count = 0;

    for (index, (_, parent_index, _)) in ranked_states.iter().enumerate() {
        if selected_count >= beam_width {
            break;
        }
        if seen_parents.insert(*parent_index) {
            selected[index] = true;
            selected_count += 1;
        }
    }

    for is_selected in &mut selected {
        if selected_count >= beam_width {
            break;
        }
        if !*is_selected {
            *is_selected = true;
            selected_count += 1;
        }
    }

    ranked_states
        .into_iter()
        .enumerate()
        .filter_map(|(index, candidate)| selected[index].then_some(candidate))
        .collect()
}

fn anchor_rank(target: i64, expression: &LocalExpression) -> (u32, u32, u16, u32, i64) {
    let value = expression.value;
    let difference = (target - value).unsigned_abs() as i64;
    let residue = if value <= target { target % value } else { difference };
    (
        bit_length(residue),
        residue.count_ones(),
        expression.cost,
        target.ilog2().abs_diff(value.ilog2()),
        value,
    )
}

fn bit_length(value: i64) -> u32 {
    if value == 0 { 0 } else { value.ilog2() + 1 }
}

fn build_catalog(
    dag: &ValueDag,
    active: &HashSet<usize>,
    starts: &[usize],
    completed_targets: &[usize],
    target: i64,
    limit: i64,
    config: SearchConfig,
) -> (ExpressionCatalog, Vec<Anchor>) {
    let mut catalog = ExpressionCatalog::default();
    let mut global_costs = Vec::with_capacity(dag.nodes.len());
    for node_id in 0..dag.nodes.len() {
        global_costs.push(if active.contains(&node_id) {
            0
        } else {
            dag.marginal_cost(node_id, active)
        });
    }
    for (node_id, node) in dag.nodes.iter().enumerate() {
        if node.value != target {
            catalog.add_global(dag, node_id, global_costs[node_id]);
        }
    }
    catalog.wire_global_dependencies(dag);

    let mut forced = Vec::new();
    forced.extend(starts.iter().copied());
    forced.extend(completed_targets.iter().copied());
    if let Some(&one) = dag.by_value.get(&1) {
        forced.push(one);
    }
    for value in [2_i64, 4, 8, 16, 32, 64] {
        if let Some(&node_id) = dag.by_value.get(&value) {
            forced.push(node_id);
        }
    }
    forced.sort_unstable();
    forced.dedup();

    let mut ranked_globals: Vec<(usize, (u32, u32, u16, u32, i64))> = dag
        .nodes
        .iter()
        .enumerate()
        .filter(|(_, node)| node.value != target)
        .map(|(node_id, node)| {
            let expression = LocalExpression {
                value: node.value,
                cost: global_costs[node_id],
                global_node: Some(node_id),
                operator: None,
                left: None,
                right: None,
            };
            (node_id, anchor_rank(target, &expression))
        })
        .collect();
    ranked_globals.sort_by_key(|item| item.1);

    let mut seed_ids = Vec::new();
    let mut seen_seeds = HashSet::new();
    for node_id in forced {
        let value = dag.nodes[node_id].value;
        if value != target {
            if let Some(&expression_id) = catalog.by_value.get(&value) {
                if seen_seeds.insert(expression_id) {
                    seed_ids.push(expression_id);
                }
            }
        }
    }
    for (node_id, _) in ranked_globals {
        if seed_ids.len() >= config.seed_limit {
            break;
        }
        let value = dag.nodes[node_id].value;
        if value == target {
            continue;
        }
        if let Some(&expression_id) = catalog.by_value.get(&value) {
            if seen_seeds.insert(expression_id) {
                seed_ids.push(expression_id);
            }
        }
    }

    let mut first_layer = Vec::new();
    for left_index in 0..seed_ids.len() {
        for right_index in 0..=left_index {
            let left = seed_ids[left_index];
            let right = seed_ids[right_index];
            for (operator, a, b) in catalog_operations(&catalog, left, right) {
                if let Some((expression_id, inserted)) =
                    catalog.add_combination(operator, a, b, limit)
                {
                    if inserted && catalog.expressions[expression_id].cost > 0 {
                        first_layer.push(expression_id);
                    }
                }
            }
        }
    }
    first_layer.sort_unstable();
    first_layer.dedup();
    first_layer.sort_by_key(|&expression_id| {
        anchor_rank(target, &catalog.expressions[expression_id])
    });
    first_layer.truncate(config.seed_limit.saturating_mul(8).max(128));

    for expression_id in first_layer {
        for &seed_id in &seed_ids {
            for (operator, a, b) in catalog_operations(&catalog, expression_id, seed_id) {
                catalog.add_combination(operator, a, b, limit);
            }
        }
    }

    let mut ranked_anchors: Vec<Anchor> = catalog
        .expressions
        .iter()
        .enumerate()
        .filter(|(_, expression)| expression.value != target)
        .map(|(expression_id, expression)| Anchor {
            expression_id,
            value: expression.value,
            rank: anchor_rank(target, expression),
        })
        .collect();
    ranked_anchors.sort_by_key(|anchor| anchor.rank);
    ranked_anchors.truncate(config.anchor_limit.max(1));
    (catalog, ranked_anchors)
}

fn catalog_operations(
    catalog: &ExpressionCatalog,
    left: usize,
    right: usize,
) -> Vec<(Operator, usize, usize)> {
    let left_value = catalog.expressions[left].value;
    let right_value = catalog.expressions[right].value;
    let mut operations = vec![(Operator::Add, left, right)];
    if left_value != right_value {
        if left_value > right_value {
            operations.push((Operator::Subtract, left, right));
            operations.push((Operator::Subtract, right, left));
        } else {
            operations.push((Operator::Subtract, right, left));
            operations.push((Operator::Subtract, left, right));
        }
    }
    operations.push((Operator::Multiply, left, right));
    if left_value % right_value == 0 {
        operations.push((Operator::Divide, left, right));
    }
    if right_value % left_value == 0 {
        operations.push((Operator::Divide, right, left));
    }
    operations
}

fn residual_rank(value: i64) -> f64 {
    value.ilog2() as f64 + (value.count_ones() as f64 * 0.015)
}

fn search_target(
    target: i64,
    catalog: &ExpressionCatalog,
    anchors: &[Anchor],
    limit: i64,
    config: SearchConfig,
) -> Vec<CompletePath> {
    if let Some(&terminal_expression) = catalog.by_value.get(&target) {
        return vec![CompletePath {
            total_cost: catalog.expressions[terminal_expression].cost,
            terminal_expression,
            reverse_steps: Vec::new(),
            residual: target,
        }];
    }

    let mut frontier = vec![FrontierState {
        value: target,
        cost: 0,
        path: Vec::new(),
        rank: residual_rank(target),
    }];
    let mut visited = HashMap::from([(target, 0_u16)]);
    let mut best_cost: Option<u16> = None;
    let mut complete_paths = Vec::new();
    let mut expansions = 0_usize;
    let lift_anchors = if config.lift_anchor_limit == 0 {
        anchors
    } else {
        &anchors[..anchors.len().min(config.lift_anchor_limit)]
    };

    for _depth in 0..config.max_depth {
        let mut next_by_value: HashMap<i64, FrontierState> = HashMap::new();
        for state in &frontier {
            for anchor in anchors {
                expansions += 1;
                if expansions > config.expansion_limit {
                    break;
                }
                if anchor.value <= 1 {
                    continue;
                }
                for (previous_value, operator, anchor_is_left) in
                    reverse_predecessors(state.value, anchor.value, limit)
                {
                    accept_predecessor(
                        target,
                        state,
                        previous_value,
                        anchor.expression_id,
                        None,
                        operator,
                        anchor_is_left,
                        catalog,
                        &visited,
                        &mut next_by_value,
                        &mut complete_paths,
                        &mut best_cost,
                        config,
                    );
                }
            }

            // Lift the residual through q * factor +/- remainder.
            for factor in lift_anchors {
                if factor.value <= 1 {
                    continue;
                }
                for remainder in lift_anchors {
                    if remainder.value <= 0 || remainder.value >= state.value {
                        continue;
                    }
                    for subtract_remainder in [false, true] {
                        expansions += 1;
                        if expansions > config.expansion_limit {
                            break;
                        }
                        let product = if subtract_remainder {
                            match state.value.checked_add(remainder.value) {
                                Some(value) => value,
                                None => continue,
                            }
                        } else {
                            state.value - remainder.value
                        };
                        if product <= 0 || product > limit || product % factor.value != 0 {
                            continue;
                        }
                        let previous_value = product / factor.value;
                        if previous_value <= 0 || previous_value >= state.value {
                            continue;
                        }
                        accept_predecessor(
                            target,
                            state,
                            previous_value,
                            factor.expression_id,
                            Some(remainder.expression_id),
                            if subtract_remainder { Operator::Subtract } else { Operator::Add },
                            false,
                            catalog,
                            &visited,
                            &mut next_by_value,
                            &mut complete_paths,
                            &mut best_cost,
                            config,
                        );
                    }
                    if expansions > config.expansion_limit {
                        break;
                    }
                }
                if expansions > config.expansion_limit {
                    break;
                }
            }
            if expansions > config.expansion_limit {
                break;
            }
        }
        let mut next: Vec<FrontierState> = next_by_value.into_values().collect();
        next.sort_by(|left, right| {
            left.rank
                .total_cmp(&right.rank)
                .then_with(|| left.cost.cmp(&right.cost))
                .then_with(|| left.value.cmp(&right.value))
        });
        next.truncate(config.beam_width.max(1));
        for state in &next {
            visited.insert(state.value, state.cost);
        }
        frontier = next;
        if frontier.is_empty() || expansions > config.expansion_limit {
            break;
        }
    }
    if config.trace {
        let radix_anchors = [
            2_i64, 4, 8, 16, 32, 64, 128, 256, 512, 1_024, 4_096, 65_536,
        ]
        .into_iter()
        .filter(|value| anchors.iter().any(|anchor| anchor.value == *value))
        .count();
        eprintln!(
            "TRACE_SEARCH target={} anchors={} lift_anchors={} expansions={} radix_anchors={} paths={}",
            target,
            anchors.len(),
            lift_anchors.len(),
            expansions,
            radix_anchors,
            complete_paths.len(),
        );
    }
    complete_paths.sort_by_key(|candidate| {
        (
            candidate.total_cost,
            candidate.reverse_steps.len(),
            candidate.residual,
            candidate.terminal_expression,
        )
    });
    complete_paths.truncate(config.candidate_limit.max(1));
    complete_paths
}

#[allow(clippy::too_many_arguments)]
fn accept_predecessor(
    root_target: i64,
    state: &FrontierState,
    previous_value: i64,
    anchor_expression: usize,
    residue_expression: Option<usize>,
    operator: Operator,
    anchor_is_left: bool,
    catalog: &ExpressionCatalog,
    visited: &HashMap<i64, u16>,
    next_by_value: &mut HashMap<i64, FrontierState>,
    complete_paths: &mut Vec<CompletePath>,
    best_cost: &mut Option<u16>,
    config: SearchConfig,
) {
    let mut path = state.path.clone();
    path.push(ReverseStep {
        current_value: state.value,
        previous_value,
        anchor_expression,
        residue_expression,
        operator,
        anchor_is_left,
    });
    let next_cost = estimated_path_cost(&path, None, catalog);
    if let Some(&terminal_expression) = catalog.by_value.get(&previous_value) {
        let total_cost = estimated_path_cost(&path, Some(terminal_expression), catalog);
        let candidate = CompletePath {
            total_cost,
            terminal_expression,
            reverse_steps: path,
            residual: previous_value,
        };
        if best_cost.is_none_or(|incumbent| candidate.total_cost < incumbent) {
            *best_cost = Some(candidate.total_cost);
        }
        let maximum_cost = best_cost
            .expect("a completed path sets the best cost")
            .saturating_add(config.candidate_slack);
        complete_paths.retain(|existing| existing.total_cost <= maximum_cost);
        if candidate.total_cost <= maximum_cost {
            complete_paths.push(candidate);
            complete_paths.sort_by_key(|candidate| {
                (
                    candidate.total_cost,
                    candidate.reverse_steps.len(),
                    candidate.residual,
                    candidate.terminal_expression,
                )
            });
            complete_paths.truncate(config.candidate_limit.max(1));
        }
        return;
    }
    if previous_value >= root_target
        || visited.get(&previous_value).is_some_and(|&prior_cost| prior_cost <= next_cost)
        || best_cost.is_some_and(|incumbent| {
            next_cost > incumbent.saturating_add(config.candidate_slack)
        })
    {
        return;
    }
    let rank = next_cost as f64 + 0.18 * residual_rank(previous_value);
    let candidate_state = FrontierState {
        value: previous_value,
        cost: next_cost,
        path,
        rank,
    };
    match next_by_value.get(&previous_value) {
        Some(existing) if existing.cost <= next_cost => {}
        _ => {
            next_by_value.insert(previous_value, candidate_state);
        }
    }
}

fn estimated_path_cost(
    path: &[ReverseStep],
    terminal_expression: Option<usize>,
    catalog: &ExpressionCatalog,
) -> u16 {
    let mut expression_ids = Vec::new();
    let mut instruction_count = 0_u16;
    for step in path {
        expression_ids.push(step.anchor_expression);
        if let Some(residue) = step.residue_expression {
            expression_ids.push(residue);
            instruction_count = instruction_count.saturating_add(2);
        } else {
            instruction_count = instruction_count.saturating_add(1);
        }
    }
    if let Some(terminal) = terminal_expression {
        expression_ids.push(terminal);
    }
    instruction_count.saturating_add(expression_cone_cost(catalog, &expression_ids))
}

fn expression_cone_cost(catalog: &ExpressionCatalog, roots: &[usize]) -> u16 {
    let mut seen = HashSet::new();
    let mut pending = roots.to_vec();
    let mut cost = 0_u16;
    while let Some(expression_id) = pending.pop() {
        if !seen.insert(expression_id) {
            continue;
        }
        let expression = &catalog.expressions[expression_id];
        if expression.global_node.is_some() && expression.cost == 0 {
            continue;
        }
        cost = cost.saturating_add(1);
        pending.extend(expression.left);
        pending.extend(expression.right);
    }
    cost
}

fn estimated_radix_cost(mut value: i64) -> u16 {
    if value <= 1 {
        return 0;
    }
    let mut digits = Vec::new();
    while value > 0 {
        let mut digit = value % 32;
        value /= 32;
        if digit > 16 {
            digit -= 32;
            value += 1;
        }
        digits.push(digit);
    }
    let leading_digit_cost = digits
        .last()
        .map(|digit| digit.abs().ilog2() as u16)
        .unwrap_or(0);
    let horner_cost = digits.len().saturating_sub(1) as u16;
    let adjustment_cost = digits[..digits.len().saturating_sub(1)]
        .iter()
        .filter(|&&digit| digit != 0)
        .count() as u16;
    leading_digit_cost
        .saturating_add(horner_cost)
        .saturating_add(adjustment_cost)
}

fn reverse_predecessors(value: i64, anchor: i64, limit: i64) -> Vec<(i64, Operator, bool)> {
    let mut result = Vec::with_capacity(4);
    if value > anchor {
        result.push((value - anchor, Operator::Add, false));
    }
    if anchor > value {
        let previous = anchor - value;
        if previous < value {
            result.push((previous, Operator::Subtract, true));
        }
    }
    if value % anchor == 0 {
        let previous = value / anchor;
        if previous < value {
            result.push((previous, Operator::Multiply, false));
        }
    }
    if value <= limit / anchor {
        result.push((value * anchor, Operator::Divide, false));
    }
    if anchor % value == 0 {
        let previous = anchor / value;
        if previous > 0 && previous < value && previous <= limit {
            result.push((previous, Operator::Divide, true));
        }
    }
    result
}

#[derive(Clone)]
struct PuzzleSolver {
    id: String,
    limit: i64,
    starts: Vec<i64>,
    targets: Vec<i64>,
    dag: ValueDag,
    start_nodes: Vec<usize>,
    target_nodes: Vec<usize>,
    active: HashSet<usize>,
    config: SearchConfig,
}

impl PuzzleSolver {
    fn new(
        id: String,
        limit: i64,
        starts: Vec<i64>,
        targets: Vec<i64>,
        config: SearchConfig,
    ) -> Self {
        Self {
            id,
            limit,
            starts,
            targets,
            dag: ValueDag::default(),
            start_nodes: Vec::new(),
            target_nodes: Vec::new(),
            active: HashSet::new(),
            config,
        }
    }

    fn solve(&mut self) -> Vec<[String; 4]> {
        self.start_nodes = self.dag.initialize_basis(&self.starts, self.limit);
        self.active.extend(self.start_nodes.iter().copied());
        self.target_nodes.clear();
        let mut states = vec![self.clone()];

        for (target_index, &target) in self.targets.iter().enumerate() {
            let remaining_targets = &self.targets[target_index + 1..];
            let mut ranked_states: Vec<RankedPuzzleState<PuzzleSolver>> = Vec::new();
            let input_states = states.len();
            let mut paths_found = 0_usize;
            let mut compile_rejections = 0_usize;
            let mut binary_fallbacks = 0_usize;
            for (parent_index, mut state) in states.into_iter().enumerate() {
                if let Some(&existing) = state.dag.by_value.get(&target) {
                    state.dag.activate_cone(existing, &mut state.active);
                    state.target_nodes.push(existing);
                    if let Some(rank) = state.state_priority(remaining_targets) {
                        ranked_states.push((rank, parent_index, state));
                    }
                    continue;
                }

                let (catalog, anchors) = build_catalog(
                    &state.dag,
                    &state.active,
                    &state.start_nodes,
                    &state.target_nodes,
                    target,
                    state.limit,
                    state.config,
                );
                let solutions =
                    search_target(target, &catalog, &anchors, state.limit, state.config);
                paths_found += solutions.len();
                let mut added_candidate = false;
                for solution in solutions {
                    let mut trial = state.clone();
                    let root = trial.materialize_solution(target, &catalog, solution);
                    trial.dag.activate_cone(root, &mut trial.active);
                    trial.target_nodes.push(root);
                    if let Some(rank) = trial.state_priority(remaining_targets) {
                        ranked_states.push((rank, parent_index, trial));
                        added_candidate = true;
                    } else {
                        compile_rejections += 1;
                    }
                }
                if !added_candidate {
                    binary_fallbacks += 1;
                    if state.config.radix_fallbacks {
                        for radix in [16_i64, 32, 64, 128, 256] {
                            let mut trial = state.clone();
                            let one = trial.dag.by_value[&1];
                            let root = trial
                                .dag
                                .ensure_radix(target, radix, one, trial.limit);
                            trial.dag.activate_cone(root, &mut trial.active);
                            trial.target_nodes.push(root);
                            if let Some(rank) = trial.state_priority(remaining_targets) {
                                ranked_states.push((rank, parent_index, trial));
                            }
                        }
                    }
                    let mut trial = state;
                    let root = trial.dag.ensure_binary(
                        target,
                        trial.dag.by_value[&1],
                        trial.limit,
                    );
                    trial.dag.activate_cone(root, &mut trial.active);
                    trial.target_nodes.push(root);
                    if let Some(rank) = trial.state_priority(remaining_targets) {
                        ranked_states.push((rank, parent_index, trial));
                    }
                }
            }
            let candidates_before_pruning = ranked_states.len();
            let beam_width = self.config.puzzle_beam_width.max(1);
            if self.config.parent_diverse_beam {
                ranked_states = retain_parent_diverse(ranked_states, beam_width);
            } else {
                ranked_states.sort_by(|left, right| left.0.cmp(&right.0));
                ranked_states.truncate(beam_width);
            }
            if self.config.trace {
                let retained = ranked_states
                    .iter()
                    .map(|(rank, _, _)| format!("{}:{}:{}", rank.0, rank.1, rank.2.len()))
                    .collect::<Vec<_>>()
                    .join(";");
                eprintln!(
                    "TRACE puzzle={} target={} depth={}/{} in={} paths={} rejected={} fallbacks={} pool={} kept={} best={}",
                    self.id,
                    target,
                    target_index + 1,
                    self.targets.len(),
                    input_states,
                    paths_found,
                    compile_rejections,
                    binary_fallbacks,
                    candidates_before_pruning,
                    ranked_states.len(),
                    retained,
                );
            }
            states = ranked_states
                .into_iter()
                .map(|(_, _, state)| state)
                .collect();
            if states.is_empty() {
                break;
            }
            if self.config.checkpoint_interval > 0
                && (target_index + 1) % self.config.checkpoint_interval == 0
                && !remaining_targets.is_empty()
            {
                if let Some(checkpoint) = best_checkpoint_program(&states, remaining_targets) {
                    write_native_program(&self.id, &checkpoint);
                }
            }
        }

        if let Some(winner) = states
            .into_iter()
            .filter_map(|state| state.compile().map(|program| (program.len(), state)))
            .min_by_key(|(length, _)| *length)
            .map(|(_, state)| state)
        {
            *self = winner;
            return self
                .compile()
                .expect("selected complete state was already compiled successfully");
        }

        // A mathematically valid graph can exceed the fixed register budget.
        // Fall back to a deterministic binary DAG instead of aborting the batch.
        self.reset_to_binary();
        let mut best = self
            .compile()
            .expect("binary fallback graph must fit the competition register budget");
        for radix in [16_i64, 32, 64, 128, 256] {
            self.reset_to_radix(radix);
            if let Some(candidate) = self.compile() {
                if candidate.len() < best.len() {
                    best = candidate;
                }
            }
        }
        if self.config.trace {
            eprintln!("TRACE_FALLBACK selected_length={}", best.len());
        }
        best
    }

    fn reset_to_binary(&mut self) {
        self.dag = ValueDag::default();
        self.active.clear();
        self.target_nodes.clear();
        self.start_nodes = self.dag.initialize_basis(&self.starts, self.limit);
        self.active.extend(self.start_nodes.iter().copied());
        let one = self.dag.by_value[&1];
        for &target in &self.targets {
            let root = self.dag.ensure_binary(target, one, self.limit);
            self.dag.activate_cone(root, &mut self.active);
            self.target_nodes.push(root);
        }
    }

    fn reset_to_radix(&mut self, radix: i64) {
        self.dag = ValueDag::default();
        self.active.clear();
        self.target_nodes.clear();
        self.start_nodes = self.dag.initialize_basis(&self.starts, self.limit);
        self.active.extend(self.start_nodes.iter().copied());
        let one = self.dag.by_value[&1];
        for &target in &self.targets {
            let root = self.dag.ensure_radix(target, radix, one, self.limit);
            self.dag.activate_cone(root, &mut self.active);
            self.target_nodes.push(root);
        }
    }

    fn state_priority(&self, remaining_targets: &[i64]) -> Option<(u64, usize, Vec<i64>)> {
        let instruction_count = self.compile()?.len();
        let mut available_nodes = self.start_nodes.clone();
        available_nodes.extend(self.target_nodes.iter().copied());
        let mut recent_active: Vec<usize> = self.active.iter().copied().collect();
        recent_active.sort_unstable_by(|left, right| right.cmp(left));
        available_nodes.extend(recent_active.into_iter().take(48));
        available_nodes.sort_unstable();
        available_nodes.dedup();

        let mut available_values: Vec<i64> = available_nodes
            .into_iter()
            .map(|node_id| self.dag.nodes[node_id].value)
            .collect();
        available_values.sort_unstable();
        available_values.dedup();

        let mut one_step_values: HashSet<i64> = available_values.iter().copied().collect();
        for left_index in 0..available_values.len() {
            let left = available_values[left_index];
            for &right in &available_values[..=left_index] {
                if let Some(sum) = left.checked_add(right).filter(|&value| value <= self.limit) {
                    one_step_values.insert(sum);
                }
                if left > right {
                    one_step_values.insert(left - right);
                } else if right > left {
                    one_step_values.insert(right - left);
                }
                if right > 0 && left <= self.limit / right {
                    one_step_values.insert(left * right);
                }
                if right > 0 && left % right == 0 {
                    one_step_values.insert(left / right);
                }
                if left > 0 && right % left == 0 {
                    one_step_values.insert(right / left);
                }
            }
        }

        let estimated_remaining: u64 = remaining_targets
            .iter()
            .map(|target| {
                if available_values.binary_search(target).is_ok() {
                    0
                } else if one_step_values.contains(target) {
                    1
                } else {
                    estimated_radix_cost(*target) as u64
                }
            })
            .sum();
        Some((
            instruction_count as u64 + estimated_remaining,
            instruction_count,
            available_values,
        ))
    }

    fn materialize_solution(
        &mut self,
        target: i64,
        catalog: &ExpressionCatalog,
        solution: CompletePath,
    ) -> usize {
        let mut memo = HashMap::new();
        let mut current = catalog.materialize(
            solution.terminal_expression,
            &mut self.dag,
            &self.active,
            self.limit,
            &mut memo,
        );
        for step in solution.reverse_steps.iter().rev() {
            assert_eq!(
                self.dag.nodes[current].value,
                step.previous_value,
                "reverse-search predecessor does not match the reconstructed path"
            );
            let anchor = catalog.materialize(
                step.anchor_expression,
                &mut self.dag,
                &self.active,
                self.limit,
                &mut memo,
            );
            current = if let Some(residue_expression) = step.residue_expression {
                let product = self
                    .dag
                    .add_operation(Operator::Multiply, current, anchor, self.limit)
                    .expect("quotient-lift multiplication must remain legal");
                let residue = catalog.materialize(
                    residue_expression,
                    &mut self.dag,
                    &self.active,
                    self.limit,
                    &mut memo,
                );
                self.dag
                    .add_operation(step.operator, product, residue, self.limit)
                    .expect("quotient-lift adjustment must remain legal")
            } else if step.anchor_is_left {
                self.dag.add_operation(step.operator, anchor, current, self.limit)
                    .expect("reverse-search reconstruction must remain legal")
            } else {
                self.dag.add_operation(step.operator, current, anchor, self.limit)
                    .expect("reverse-search reconstruction must remain legal")
            };
            if self.dag.nodes[current].value != step.current_value {
                panic!("reverse-search path reconstructed an unexpected value");
            }
        }
        assert_eq!(self.dag.nodes[current].value, target);
        current
    }

    fn compile(&self) -> Option<Vec<[String; 4]>> {
        let mut needed = HashSet::new();
        let mut order = Vec::new();
        fn visit(
            dag: &ValueDag,
            node_id: usize,
            needed: &mut HashSet<usize>,
            order: &mut Vec<usize>,
        ) {
            if !needed.insert(node_id) {
                return;
            }
            if let Some(left) = dag.nodes[node_id].left {
                visit(dag, left, needed, order);
                visit(
                    dag,
                    dag.nodes[node_id].right.expect("operation has two operands"),
                    needed,
                    order,
                );
                order.push(node_id);
            }
        }
        for &target_node in &self.target_nodes {
            visit(&self.dag, target_node, &mut needed, &mut order);
        }

        let mut uses: Vec<Vec<usize>> = vec![Vec::new(); self.dag.nodes.len()];
        for (position, &node_id) in order.iter().enumerate() {
            let node = &self.dag.nodes[node_id];
            let left = node.left.expect("compiled node has a left operand");
            let right = node.right.expect("compiled node has a right operand");
            uses[left].push(position);
            if right != left {
                uses[right].push(position);
            }
        }
        let mut use_cursor = vec![0_usize; self.dag.nodes.len()];
        let mut bank = vec![None; 48];
        for (register, &node_id) in self.start_nodes.iter().enumerate() {
            bank[register] = Some(node_id);
        }
        let mut program = Vec::new();

        for &node_id in &order {
            let node = &self.dag.nodes[node_id];
            if bank.contains(&Some(node_id)) {
                if let Some(left) = node.left {
                    use_cursor[left] += 1;
                    if let Some(right) = node.right.filter(|&right| right != left) {
                        use_cursor[right] += 1;
                    }
                }
                continue;
            }
            let left_node = node.left.expect("compiled node has a left operand");
            let right_node = node.right.expect("compiled node has a right operand");
            let left_register = bank
                .iter()
                .position(|entry| *entry == Some(left_node))?;
            let right_register = bank
                .iter()
                .position(|entry| *entry == Some(right_node))?;

            for operand in if left_node == right_node {
                vec![left_node]
            } else {
                vec![left_node, right_node]
            } {
                use_cursor[operand] += 1;
            }

            let destination = bank
                .iter()
                .position(Option::is_none)
                .or_else(|| {
                    bank.iter()
                        .enumerate()
                        .filter(|(register, _)| {
                            *register != left_register && *register != right_register
                        })
                        .max_by_key(|(_, entry)| {
                            let node_id = entry.expect("occupied register");
                            uses[node_id]
                                .get(use_cursor[node_id])
                                .copied()
                                .unwrap_or(usize::MAX)
                        })
                        .map(|(register, _)| register)
                })
                ?;

            let operator = node.operator.expect("compiled node has an operator");
            program.push([
                operator.symbol().to_string(),
                left_register.to_string(),
                right_register.to_string(),
                destination.to_string(),
            ]);
            bank[destination] = Some(node_id);
        }
        Some(program)
    }
}

fn best_checkpoint_program(
    states: &[PuzzleSolver],
    remaining_targets: &[i64],
) -> Option<Vec<[String; 4]>> {
    states
        .iter()
        .take(4)
        .flat_map(|state| {
            [None, Some(16_i64), Some(32), Some(64), Some(128), Some(256)]
                .into_iter()
                .filter_map(|radix| state.complete_with_suffix(remaining_targets, radix))
        })
        .min_by_key(Vec::len)
}

impl PuzzleSolver {
    fn complete_with_suffix(
        &self,
        remaining_targets: &[i64],
        radix: Option<i64>,
    ) -> Option<Vec<[String; 4]>> {
        let mut completed = self.clone();
        for &target in remaining_targets {
            let root = if let Some(&existing) = completed.dag.by_value.get(&target) {
                existing
            } else {
                let one = completed.dag.by_value[&1];
                match radix {
                    Some(base) => completed
                        .dag
                        .ensure_radix(target, base, one, completed.limit),
                    None => completed.dag.ensure_binary(target, one, completed.limit),
                }
            };
            completed.dag.activate_cone(root, &mut completed.active);
            completed.target_nodes.push(root);
        }
        completed.compile()
    }
}

fn write_native_program(id: &str, program: &[[String; 4]]) {
    print!("{}|{}|", id, program.len());
    for (index, instruction) in program.iter().enumerate() {
        if index > 0 {
            print!(";");
        }
        print!(
            "{}:{}:{}:{}",
            instruction[0], instruction[1], instruction[2], instruction[3]
        );
    }
    println!();
    io::stdout().flush().expect("native program output flush failed");
}

fn parse_config(args: &[String]) -> Result<SearchConfig, String> {
    let mut config = SearchConfig {
        beam_width: 32,
        max_depth: 5,
        seed_limit: 48,
        anchor_limit: 96,
        lift_anchor_limit: 0,
        expansion_limit: 250_000,
        candidate_slack: 2,
        candidate_limit: 8,
        puzzle_beam_width: 1,
        checkpoint_interval: 0,
        parent_diverse_beam: false,
        radix_fallbacks: false,
        trace: false,
    };
    let mut index = 1;
    while index < args.len() {
        if index + 1 >= args.len() {
            return Err(format!("missing value for {}", args[index]));
        }
        let value = args[index + 1]
            .parse::<usize>()
            .map_err(|_| format!("invalid integer for {}", args[index]))?;
        match args[index].as_str() {
            "--width" => config.beam_width = value.max(1),
            "--depth" => config.max_depth = value.max(1),
            "--seeds" => config.seed_limit = value.max(1),
            "--anchors" => config.anchor_limit = value.max(1),
            "--lift-anchors" => config.lift_anchor_limit = value,
            "--expansions" => config.expansion_limit = value.max(1),
            "--candidate-slack" => config.candidate_slack = value.min(u16::MAX as usize) as u16,
            "--candidate-limit" => config.candidate_limit = value.max(1),
            "--puzzle-beam" => config.puzzle_beam_width = value.max(1),
            "--checkpoint-interval" => config.checkpoint_interval = value,
            "--parent-diverse-beam" => config.parent_diverse_beam = value != 0,
            "--radix-fallbacks" => config.radix_fallbacks = value != 0,
            "--trace" => config.trace = value != 0,
            option => return Err(format!("unknown option {option}")),
        }
        index += 2;
    }
    Ok(config)
}

fn parse_puzzle(line: &str, config: SearchConfig) -> Result<PuzzleSolver, String> {
    let mut fields = line.split_whitespace();
    let id = fields.next().ok_or("missing puzzle ID")?.to_string();
    let limit = fields
        .next()
        .ok_or("missing value limit")?
        .parse::<i64>()
        .map_err(|_| "invalid value limit")?;
    let _register_count = fields
        .next()
        .ok_or("missing register count")?
        .parse::<usize>()
        .map_err(|_| "invalid register count")?;
    let start_count = fields
        .next()
        .ok_or("missing start count")?
        .parse::<usize>()
        .map_err(|_| "invalid start count")?;
    let target_count = fields
        .next()
        .ok_or("missing target count")?
        .parse::<usize>()
        .map_err(|_| "invalid target count")?;
    let mut starts = Vec::with_capacity(start_count);
    for _ in 0..start_count {
        starts.push(
            fields
                .next()
                .ok_or("missing starting value")?
                .parse::<i64>()
                .map_err(|_| "invalid starting value")?,
        );
    }
    let mut targets = Vec::with_capacity(target_count);
    for _ in 0..target_count {
        targets.push(
            fields
                .next()
                .ok_or("missing target")?
                .parse::<i64>()
                .map_err(|_| "invalid target")?,
        );
    }
    if fields.next().is_some() {
        return Err("unexpected trailing puzzle fields".to_string());
    }
    if limit <= 0 || starts.is_empty() || targets.is_empty() || targets.len() > 64 {
        return Err("puzzle dimensions are outside the solver's supported range".to_string());
    }
    Ok(PuzzleSolver::new(id, limit, starts, targets, config))
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let config = match parse_config(&args) {
        Ok(config) => config,
        Err(message) => {
            eprintln!("configuration error: {message}");
            std::process::exit(2);
        }
    };
    let stdin = io::stdin();
    for line in stdin.lock().lines() {
        let line = match line {
            Ok(line) if !line.trim().is_empty() => line,
            Ok(_) => continue,
            Err(error) => {
                eprintln!("input error: {error}");
                std::process::exit(2);
            }
        };
        let mut puzzle = match parse_puzzle(&line, config) {
            Ok(puzzle) => puzzle,
            Err(message) => {
                eprintln!("puzzle parse error: {message}");
                std::process::exit(2);
            }
        };
        let program = puzzle.solve();
        write_native_program(&puzzle.id, &program);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reverse_search_inverts_exact_division_with_a_bounded_larger_predecessor() {
        let root_target = 320;
        let first_step = reverse_predecessors(root_target, 32, 1_000);
        assert!(first_step.contains(&(10, Operator::Multiply, false)));

        let second_step = reverse_predecessors(10, 9, 1_000);
        assert!(second_step.contains(&(90, Operator::Divide, false)));
        assert!(90 < root_target);
        assert!(reverse_predecessors(10, 100, 1_000)
            .iter()
            .all(|(predecessor, _, _)| *predecessor <= 1_000));
    }

    #[test]
    fn reverse_search_can_reach_an_anchor_through_exact_division() {
        let mut dag = ValueDag::default();
        let ids = [9, 32, 90].map(|value| dag.add_start(value));
        let mut catalog = ExpressionCatalog::default();
        let expression_ids = ids.map(|node_id| catalog.add_global(&dag, node_id, 0));
        let mut anchors: Vec<Anchor> = expression_ids
            .iter()
            .map(|&expression_id| {
                let expression = &catalog.expressions[expression_id];
                Anchor {
                    expression_id,
                    value: expression.value,
                    rank: anchor_rank(320, expression),
                }
            })
            .collect();
        anchors.sort_by_key(|anchor| anchor.rank);
        let config = SearchConfig {
            beam_width: 64,
            max_depth: 2,
            seed_limit: 0,
            anchor_limit: 64,
            lift_anchor_limit: 0,
            expansion_limit: 10_000,
            candidate_slack: 2,
            candidate_limit: 8,
            puzzle_beam_width: 1,
            checkpoint_interval: 0,
            parent_diverse_beam: false,
            radix_fallbacks: false,
            trace: false,
        };

        let paths = search_target(320, &catalog, &anchors, 1_000, config);

        assert!(paths.iter().any(|path| {
            path.terminal_expression == expression_ids[2]
                && path.reverse_steps.len() == 2
                && path.total_cost == 2
        }));
    }

    #[test]
    fn parent_diverse_beam_keeps_best_child_per_parent_before_global_fill() {
        let ranked = vec![
            ((1, 10, vec![1]), 0, "parent-zero-best"),
            ((2, 10, vec![2]), 0, "parent-zero-second"),
            ((3, 10, vec![3]), 1, "parent-one-best"),
            ((4, 10, vec![4]), 1, "parent-one-second"),
            ((5, 10, vec![5]), 2, "parent-two-best"),
        ];

        let selected = retain_parent_diverse(ranked, 4);
        let labels: Vec<&str> = selected
            .iter()
            .map(|(_, _, label)| *label)
            .collect();

        assert_eq!(
            labels,
            vec![
                "parent-zero-best",
                "parent-zero-second",
                "parent-one-best",
                "parent-two-best",
            ]
        );
    }

    #[test]
    fn compiler_rejects_a_dag_with_more_than_48_live_values() {
        let limit = 1_000;
        let mut dag = ValueDag::default();
        let one = dag.add_start(1);
        let mut chain = vec![one];
        for _ in 2..=50 {
            let previous = *chain.last().expect("the chain starts at one");
            chain.push(
                dag.add_operation(Operator::Add, previous, one, limit)
                    .expect("the test chain stays within the value limit"),
            );
        }
        let final_value = *chain.last().expect("the chain contains fifty values");
        let targets: Vec<i64> = chain[..50]
            .iter()
            .map(|&node_id| dag.nodes[final_value].value + dag.nodes[node_id].value)
            .collect();
        let target_nodes: Vec<usize> = chain[..50]
            .iter()
            .map(|&node_id| {
                dag.add_operation(Operator::Add, final_value, node_id, limit)
                    .expect("the test targets stay within the value limit")
            })
            .collect();
        let mut active = HashSet::new();
        active.insert(one);
        let solver = PuzzleSolver {
            id: "register-pressure".to_string(),
            limit,
            starts: vec![1],
            targets,
            dag,
            start_nodes: vec![one],
            target_nodes,
            active,
            config: SearchConfig {
                beam_width: 1,
                max_depth: 1,
                seed_limit: 1,
                anchor_limit: 1,
                lift_anchor_limit: 0,
                expansion_limit: 1,
                candidate_slack: 2,
                candidate_limit: 8,
                puzzle_beam_width: 1,
                checkpoint_interval: 0,
                parent_diverse_beam: false,
                radix_fallbacks: false,
                trace: false,
            },
        };

        assert!(solver.compile().is_none());
    }

    #[test]
    fn reverse_path_cost_counts_shared_global_ancestors_once() {
        let catalog = ExpressionCatalog {
            expressions: vec![
                LocalExpression {
                    value: 1,
                    cost: 0,
                    global_node: Some(0),
                    operator: None,
                    left: None,
                    right: None,
                },
                LocalExpression {
                    value: 2,
                    cost: 0,
                    global_node: Some(1),
                    operator: None,
                    left: None,
                    right: None,
                },
                LocalExpression {
                    value: 3,
                    cost: 1,
                    global_node: Some(2),
                    operator: None,
                    left: Some(0),
                    right: Some(1),
                },
                LocalExpression {
                    value: 4,
                    cost: 2,
                    global_node: Some(3),
                    operator: None,
                    left: Some(2),
                    right: Some(0),
                },
                LocalExpression {
                    value: 5,
                    cost: 2,
                    global_node: Some(4),
                    operator: None,
                    left: Some(2),
                    right: Some(1),
                },
            ],
            by_value: HashMap::new(),
        };
        let path = [
            ReverseStep {
                current_value: 10,
                previous_value: 7,
                anchor_expression: 3,
                residue_expression: None,
                operator: Operator::Add,
                anchor_is_left: false,
            },
            ReverseStep {
                current_value: 7,
                previous_value: 2,
                anchor_expression: 4,
                residue_expression: None,
                operator: Operator::Add,
                anchor_is_left: false,
            },
        ];

        assert_eq!(estimated_path_cost(&path, None, &catalog), 5);
    }

    #[test]
    fn catalog_wires_dependencies_after_all_global_values_are_loaded() {
        let mut dag = ValueDag::default();
        let two = dag.add_start(2);
        let three = dag.add_start(3);
        let one = dag.add_start(1);
        let five = dag
            .add_operation(Operator::Add, two, three, 100)
            .expect("five is within the test limit");
        let four = dag
            .add_operation(Operator::Add, two, two, 100)
            .expect("four is within the test limit");
        assert_eq!(five, 3);
        assert_eq!(four, 4);
        dag.update_inactive_recipe(Operator::Add, four, one, 5, 100, &HashSet::new())
            .expect("the replacement producer remains acyclic");

        let mut catalog = ExpressionCatalog::default();
        for node_id in 0..dag.nodes.len() {
            catalog.add_global(&dag, node_id, dag.marginal_cost(node_id, &HashSet::new()));
        }
        catalog.wire_global_dependencies(&dag);

        let five_expression = catalog.by_value[&5];
        assert_eq!(catalog.expressions[five_expression].left, Some(catalog.by_value[&4]));
        assert_eq!(catalog.expressions[five_expression].right, Some(catalog.by_value[&1]));
    }
}
