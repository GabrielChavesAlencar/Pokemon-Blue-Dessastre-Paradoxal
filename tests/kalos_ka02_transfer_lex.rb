require_relative "../qa/kalos_mapids_transfer_lex"
require "minitest/autorun"

class KalosTransferLexTest < Minitest::Test
  def test_reports_only_narrow_producer_roles
    code = <<~'SOURCE'
      $game_temp.player_new_map_id = $game_temp.fly_destination[0] # RPG menu result
      $game_temp.player_new_map_id = @parameters[1]
      $game_temp.player_new_map_id = $game_variables[@parameters[1]]
      $game_temp.player_new_map_id = point[0] + 9
      reserve_transfer(user_choice, 1, 2)
    SOURCE
    roles = []
    summary = KalosTransferLex.summary(code, dynamic: roles)
    assert_equal 5, summary[:computed]
    assert_equal %w[FLY_SELECTION DIRECT_EVENT_PARAMETER VARIABLE_EVENT_PARAMETER UNCLASSIFIED COMPUTED_CALL], roles
  end

  def test_distinguishes_syntax_from_text_and_unresolved_from_literals
    code = <<~'SOURCE'
      # reserve_transfer(280, 5, 5)
      "pbTransferPlayer(281, 5, 5)"
      note = <<~EOF
        player_new_map_id = 12
      EOF
      def self.pbWarpToMap(region)
      end
      def reserve_transfer(id, x, y)
      end
      pbWarpToMap(region)
      reserve_transfer(17, 5, 5)
      $game_temp.player_new_map_id = point[0]
      @player_new_map_id = 0
      $game_temp.player_new_map_id = 77 # literal with donor-style inline comment
      @player_new_map_id = 2 + get_offset
    SOURCE
    count = KalosTransferLex.summary(code)
    assert_equal({numeric_positive: 2, zero_sentinel: 1, computed: 2, computed_calls: 0, computed_assignments: 2, selector: 1, definitions: 2}, count)
  end
end
