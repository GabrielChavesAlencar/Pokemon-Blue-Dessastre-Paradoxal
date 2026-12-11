# Read-only witness for the disposable R06 walk. Do not load in release builds.
module BlueKalosR06WalkWitness
  def observe(t)
    r,m,call=t.self,t.method_id,t.event==:call
    if r.equal?(BlueKalosCamphrier) && m==:r06_blocked
      need(pos.first==5112 && BlueKalosCamphrier.r05_open? && !BlueKalosCamphrier.r06_open?,
           "wrong open state at the physical R06 guard")
      mark(call ? "r06_gate_refused" : "r06_gate_dialog_finished","5112")
    elsif r.equal?(BlueKalosCamphrier) && m==:keeper
      flags=BlueKalosOpening.flags
      keeper=$game_map.events[401] if pos.first==5139
      if call
        need(@marks["r06_gate_dialog_finished"] &&
             keeper && keeper.x==9 && keeper.y==4 && keeper.trigger==0 &&
             $game_player.pbFacingEvent(true).equal?(keeper) &&
             BlueKalosCamphrier.keeper_context?(flags) && !BlueKalosCamphrier.r06_open? &&
             flags["sycamore_won"]==true && flags["sycamore_partner"]=="BULBASAUR",
             "castle actor did not start after the legitimate story chain")
        mark("r06_keeper_dialog_started","5139,401")
      else
        need(@marks["r06_keeper_dialog_started"] && t.return_value==true &&
             flags["shabboneau_briefed"]==true && BlueKalosCamphrier.r06_open? &&
             flags["palace_flute_loan"]!=true,"native Keeper briefing did not open R06")
        mark("r06_keeper_briefed","5139,401")
      end
    end
    super
  rescue StandardError => e
    File.binwrite(File.join(BlueKalosNativeWalk::ROOT,"error.txt"),e.full_message)
    exit! 1
  end
end
BlueKalosNativeWalk.singleton_class.prepend(BlueKalosR06WalkWitness)
