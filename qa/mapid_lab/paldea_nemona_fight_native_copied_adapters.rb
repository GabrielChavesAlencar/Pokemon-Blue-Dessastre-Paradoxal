# Copied initializer text only. Actual game scripts and battle mode are not changed.
require_relative "paldea_nemona_fight_native_owner_guard"
module PaldeaA04nCopiedAdapters
  ROOT=File.expand_path("../..",__dir__)
  def self.swap(src,from,to)
    raise "expected exactly one adapter anchor" unless src.scan(from).length==1
    src.sub(from,to)
  end
  def self.copy(layer)
    file={campaign:"Campaign.rb",story:"Story.rb"}.fetch(layer)
    source=File.binread(File.join(ROOT,"scripts","battle_polish",file)).gsub("\r\n","\n")
    name="  module Teams\n"
    raise "missing unique teams adapter" unless source.scan(name).length==1
    start=source.index(name)
    stop=source.index((layer==:story ? "\n    def pbCanMegaEvolve?" : "\n  module Preparation"),start)
    raise "missing adapter end" unless stop
    body=source[start...stop]
    body+="\n  end\n" if layer==:story
    marker="    def initialize(*args)\n"
    body=swap(body,marker,marker+
      "      fixed_nemona=PaldeaA04nNemonaExactOwner.fixed_roster?(:#{layer},self,args)\n")
    if layer==:campaign
      body=swap(body,"      if BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n",
                      "      if !fixed_nemona && BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n")
      body=swap(body,"      BlueTrainerMoves.apply(self) if BlueCampaign.active? && trainerBattle?\n",
                     "      BlueTrainerMoves.apply(self) if !fixed_nemona && BlueCampaign.active? && trainerBattle?\n")
    else
      body=swap(body,"        if @blue_story_cap\n","        if @blue_story_cap && !fixed_nemona\n")
    end
    isolated=Module.new
    isolated.module_eval(body,"#{file}:in_memory_A04n",1)
    isolated.const_get(:Teams)
  end
end
