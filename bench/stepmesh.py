"""Mesh a STEP file. usage: stepmesh.py in.step out.stl size"""
import sys, cadquery as cq
s = cq.Compound.makeCompound(cq.importers.importStep(sys.argv[1]).solids().vals())
s.exportStl(sys.argv[2], float(sys.argv[3]) / 4000, 0.1, relative=False)
