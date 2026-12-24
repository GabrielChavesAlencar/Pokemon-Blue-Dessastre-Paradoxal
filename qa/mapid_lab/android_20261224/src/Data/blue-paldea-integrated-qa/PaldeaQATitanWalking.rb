# Android QA only: render the supplied 4x4 walking sheets on exact native Titan actors.
module PaldeaQATitanWalking
  LEGENDS = {
    8018 => {
      3 => [30,35,"Paldea: Legends sky first [QA]",:sky,:first,"PaldeaQATitanBombirdier"],
      4 => [22,27,"Paldea: Legends sky rematch [QA]",:sky,:rematch,"PaldeaQATitanBombirdier"]
    }.freeze,
    8023 => {
      5 => [56,29,"Paldea: Legends steel first [QA]",:steel,:first,"PaldeaQATitanOrthworm"],
      2 => [63,25,"Paldea: Legends steel rematch [QA]",:steel,:rematch,"PaldeaQATitanOrthworm"]
    }.freeze,
    8036 => {
      1 => [38,32,"Paldea: Legends dragon bait [QA]",:dragon,:bait,"PaldeaQATitanTatsugiri"],
      2 => [39,30,"Paldea: Legends dragon first [QA]",:dragon,:first,"PaldeaQATitanDondozo"],
      3 => [42,30,"Paldea: Legends dragon rematch [QA]",:dragon,:rematch,"PaldeaQATitanDondozo"],
      4 => [41,31,"Paldea: Legends dragon tatsugiri [QA]",:dragon,:tatsugiri,"PaldeaQATitanTatsugiri"]
    }.freeze,
    8034 => {
      3 => [50,29,"Paldea: Quaking Earth Titan at Asado [QA]",:asado,nil,"PaldeaQATitanGreatTusk"],
      4 => [37,28,"Paldea: Quaking Earth Titan with Arven [QA]",:asado,:pursuit,"PaldeaQATitanGreatTusk"]
    }.freeze
  }.freeze
  PLACEHOLDER="PaldeaQAAsadoTraces".freeze
  def self.asset(id,map,event,global)
    rows=LEGENDS[map]
    return nil unless rows && event && global
    row=rows[id]
    return nil unless row && row[0]==event.x && row[1]==event.y && row[2]==event.name
    quest,step,asset=row[3],row[4],row[5]
    if quest==:asado
      return nil unless PaldeaTreasureHunt.briefed?(global) &&
        PaldeaAsadoTitan.edition(global)==:Scarlet && PaldeaAsadoTitan.stage(global)==step
    else
      return nil unless PaldeaLegendsTrail.active_step?(global,quest,step)
    end
    asset
  end
  module Graphics
    def character_name
      raw=super
      return raw unless raw==PaldeaQATitanWalking::PLACEHOLDER && $PokemonGlobal
      PaldeaQATitanWalking.asset(@id,@map_id,@event,$PokemonGlobal) || raw
    end
    def update
      return super unless @character_name==PaldeaQATitanWalking::PLACEHOLDER && $PokemonGlobal
      skin=PaldeaQATitanWalking.asset(@id,@map_id,@event,$PokemonGlobal)
      if skin && !@paldea_qa_titan_skin_logged
        @paldea_qa_titan_skin_logged=true
        Paldea02.note("TITAN_WALKING_SPRITE #{@map_id}/#{@id} #{skin}")
      end
      return super unless skin
      prev=@step_anime
      begin
        @step_anime=true
        super
      ensure
        @step_anime=prev
      end
    end
  end
end
Game_Event.prepend(PaldeaQATitanWalking::Graphics) if BlueKalosAndroidBoot.owned?
