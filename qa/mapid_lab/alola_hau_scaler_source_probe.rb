# Creates in-memory QA copies only. No writes, code installation or game.
module AlolaHauScalerSourceProbe
  ROOT=File.expand_path("../..",__dir__)
  PORTS={campaign:"scripts/battle_polish/Campaign.rb",story:"scripts/battle_polish/Story.rb"}.freeze

  def self.patch_once(src, before, after)
    raise "upstream adapter anchor drift" unless src.scan(before).size==1
    src.sub(before,after)
  end

  def self.preview(layer, src)
    head="  module Teams\n    def initialize(*args)\n"
    patched=patch_once(src,head,head+
       "      fixed_alola_hau=AlolaFirstHauRoster.keep_fixed?(:#{layer},self,args)\n")
    case layer
    when :campaign
      patched=patch_once(patched,
        "      if BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n",
        "      if !fixed_alola_hau && BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n")
      patch_once(patched,
        "      BlueTrainerMoves.apply(self) if BlueCampaign.active? && trainerBattle?\n",
        "      BlueTrainerMoves.apply(self) if !fixed_alola_hau && BlueCampaign.active? && trainerBattle?\n")
    when :story
      # Preserve Story-context tracking and its normal battle mechanics.
      patch_once(patched,"        if @blue_story_cap\n","        if @blue_story_cap && !fixed_alola_hau\n")
    else
      raise "unknown source adapter"
    end
  end

  def self.teams(layer, patched)
    src=File.binread(File.join(ROOT,PORTS.fetch(layer)))
    src=preview(layer,src) if patched
    start=src.index("  module Teams\n")
    raise "missing real source Teams module" unless start
    # Use the actual initializer with attributed story/campaign methods; no
    # edits to unrelated methods, source files or application load paths.
    suffix= layer==:story ? "\n    def pbCanMegaEvolve?" : "\n  module Preparation"
    finish=src.index(suffix,start)
    raise "unexpected adapter body" unless finish
    body=src[start...finish]
    body+="\n  end\n" if layer==:story
    context=Module.new
    context.module_eval(body,PORTS.fetch(layer),1)
    context.const_get(:Teams)
  end
end
